#!/usr/bin/env python3
"""Summarise which commands needed approval or were blocked.

Reads the permission-system review log and prints totals and per-command
groups. It never writes anything.

One permission request produces several log events that share a `requestId`,
so events are collected per request first and each request is counted once.
"""

import argparse
import json
import shlex
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

Event = dict[str, Any]

EXTENSION_DIR = Path.home() / ".pi/agent/extensions/pi-permission-system"
DEFAULT_LOG = EXTENSION_DIR / "logs/pi-permission-system-permission-review.jsonl"

SESSION_RESOLUTIONS = {"approved_for_serving_session", "approved_for_session"}
HAND_DECISIONS = {"permission_request.approved", "permission_request.denied"}
AUTOMATIC_EVENTS = {
    "forwarded_permission.auto_approved",
    "permission_request.session_approved",
}

COMBINED_GROUP = "combined, not analysed"
NO_COMMAND_GROUP = "(no command)"
COMBINED_FIRST_WORDS = {"for", "while", "if", "set", "exit"}
COMBINED_FIRST_CHARS = {"(", ")", "["}
TWO_WORD_COMMANDS = {"git", "nix", "npm", "docker"}


class Outcome(Enum):
    """How a permission request ended."""

    ONCE = "approved once"
    SESSION = "approved for session"
    AUTOMATIC = "automatic"
    DENIED = "denied by me"
    BLOCKED = "blocked"


RUN_OUTCOMES = (Outcome.ONCE, Outcome.SESSION, Outcome.AUTOMATIC)
ANSWERED_BY_USER = (Outcome.ONCE, Outcome.SESSION, Outcome.DENIED)


# --- Reading the log ---------------------------------------------------------


@dataclass
class Request:
    """Everything the log says about one permission request."""

    started: datetime
    command: str | None = None
    parts: list[str] = field(default_factory=list)
    rules: set[str] = field(default_factory=set)
    session_ids: set[str] = field(default_factory=set)
    blocked: bool = False
    denied_by_user: bool = False
    decided_by_user: bool = False
    approved_for_session: bool = False
    automatic: bool = False
    waiting_since: datetime | None = None
    decided_at: datetime | None = None

    def add_event(self, event: Event, timestamp: datetime) -> None:
        name = str(event.get("event"))
        by_user = is_decided_by_user(event)

        self.started = min(self.started, timestamp)
        self._add_commands(event)
        self._add_text(self.rules, event.get("matchedPattern"))
        self._add_text(self.session_ids, event.get("targetSessionId"))

        self.blocked |= name == "permission_request.blocked"
        self.automatic |= name in AUTOMATIC_EVENTS
        self.decided_by_user |= by_user
        self.denied_by_user |= by_user and name.endswith(".denied")
        self.approved_for_session |= (
            by_user and event.get("resolution") in SESSION_RESOLUTIONS
        )

        if name == "permission_request.waiting":
            self.waiting_since = earliest(self.waiting_since, timestamp)
        if by_user and name in HAND_DECISIONS:
            self.decided_at = earliest(self.decided_at, timestamp)

    def _add_commands(self, event: Event) -> None:
        """Record the main command and the other parts Pi asked about."""
        command = event.get("command")
        others = event.get("otherAskingUnits")
        candidates = [command, *(others if isinstance(others, list) else [])]

        for part in candidates:
            if isinstance(part, str) and part.strip() and part not in self.parts:
                self.parts.append(part)

        if self.command is None and isinstance(command, str) and command.strip():
            self.command = command

    @staticmethod
    def _add_text(values: set[str], value: object) -> None:
        if isinstance(value, str) and value:
            values.add(value)

    @property
    def outcome(self) -> Outcome | None:
        """The single outcome, or None if the request should be ignored.

        The order matters. `resolution: approved` alone proves nothing, because
        automatic approvals log it too.
        """
        if self.blocked:
            return Outcome.BLOCKED
        if self.denied_by_user:
            return Outcome.DENIED
        if self.approved_for_session:
            return Outcome.SESSION
        if self.decided_by_user:
            return Outcome.ONCE
        if self.automatic:
            return Outcome.AUTOMATIC
        return None

    @property
    def seconds_waiting(self) -> float:
        """How long the request waited for the user to answer."""
        if self.outcome not in ANSWERED_BY_USER:
            return 0.0
        if self.waiting_since is None or self.decided_at is None:
            return 0.0
        return max(0.0, (self.decided_at - self.waiting_since).total_seconds())

    def belongs_to(self, session_id: str) -> bool:
        """Blocked and direct requests carry no session id, so keep them."""
        return self.blocked or not self.session_ids or session_id in self.session_ids


def parse_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def earliest(current: datetime | None, new: datetime) -> datetime:
    return new if current is None else min(current, new)


def is_decided_by_user(event: Event) -> bool:
    decided_by = event.get("decidedBy")
    return isinstance(decided_by, dict) and decided_by.get("kind") == "user"


def read_events(log_path: Path) -> Iterator[Event]:
    """Yield each valid JSON object, skipping broken lines."""
    with log_path.open(encoding="utf-8", errors="replace") as log:
        for line in log:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                yield event


def load_requests(
    log_path: Path,
    since: datetime,
    until: datetime | None,
    session_id: str | None,
) -> list[Request]:
    requests: dict[str, Request] = {}
    for event in read_events(log_path):
        request_id = event.get("requestId")
        timestamp = parse_timestamp(event.get("timestamp"))
        if isinstance(request_id, str) and timestamp is not None:
            request = requests.setdefault(request_id, Request(started=timestamp))
            request.add_event(event, timestamp)

    def is_wanted(request: Request) -> bool:
        return (
            request.outcome is not None
            and request.started >= since
            and (until is None or request.started <= until)
            and (session_id is None or request.belongs_to(session_id))
        )

    return sorted(filter(is_wanted, requests.values()), key=lambda r: r.started)


# --- Grouping commands -------------------------------------------------------


def has_shell_operator(command: str) -> bool:
    """True if `&&`, `||`, `;`, `|` or a newline appears outside quotes."""
    quote: str | None = None
    escaped = False
    for index, char in enumerate(command):
        if escaped:
            escaped = False
        elif char == "\\" and quote != "'":
            escaped = True
        elif quote:
            if char == quote:
                quote = None
        elif char in "'\"":
            quote = char
        elif char in ";|\n" or command.startswith("&&", index):
            return True
    return False


def is_combined(command: str) -> bool:
    """True for loops, conditions, subshells and chained commands."""
    return (
        command[0] in COMBINED_FIRST_CHARS
        or command.split(maxsplit=1)[0] in COMBINED_FIRST_WORDS
        or has_shell_operator(command)
    )


def group_name(command: str) -> str:
    """Name the group for one command: `sed`, `git commit`, and so on."""
    command = command.strip()
    if is_combined(command):
        return COMBINED_GROUP

    try:
        words = shlex.split(command)
    except ValueError:
        words = command.split()

    # `git -C <path> status` belongs with `git status`.
    while words[0] == "git" and words[1:2] == ["-C"]:
        words = ["git", *words[3:]]

    length = 2 if words[0] in TWO_WORD_COMMANDS else 1
    return " ".join(words[:length])


@dataclass
class Group:
    """All the requests for one kind of command."""

    name: str
    example: str
    asked: int = 0
    waiting: float = 0.0
    rules: set[str] = field(default_factory=set)
    outcomes: Counter[Outcome] = field(default_factory=Counter)

    @property
    def runs(self) -> int:
        return sum(self.outcomes[outcome] for outcome in RUN_OUTCOMES)

    @property
    def sort_key(self) -> tuple[int, int, float, str]:
        """Session approvals first, then runs, then waiting time."""
        return (-self.outcomes[Outcome.SESSION], -self.runs, -self.waiting, self.name)


def build_groups(requests: list[Request]) -> list[Group]:
    """Group requests by command. One request can appear in several groups."""
    groups: dict[str, Group] = {}
    for request in requests:
        assert request.outcome is not None  # load_requests removes these

        examples: dict[str, str] = {}
        for part in request.parts or [NO_COMMAND_GROUP]:
            name = group_name(part) if request.parts else NO_COMMAND_GROUP
            examples.setdefault(name, part)

        for name, example in examples.items():
            group = groups.setdefault(name, Group(name, example))
            group.asked += 1
            group.outcomes[request.outcome] += 1
            group.rules |= request.rules

        # Count the wait once, against the command the prompt was about.
        main = group_name(request.command) if request.command else next(iter(examples))
        groups[main].waiting += request.seconds_waiting

    return sorted(groups.values(), key=lambda group: group.sort_key)


# --- Output ------------------------------------------------------------------

GROUP_HEADERS = [
    "Command",
    "Asked",
    "Runs",
    "Once",
    "Session",
    "Auto",
    "Denied",
    "Blocked",
    "Waited",
    "Rule",
]


def format_table(rows: list[list[str]]) -> str:
    """Line up columns. The first row is the header."""
    widths = [max(map(len, column)) for column in zip(*rows)]
    lines = []
    for row in rows:
        cells = [cell.ljust(width) for cell, width in zip(row, widths)]
        lines.append("  ".join(cells).rstrip())
    return "\n".join(lines)


def format_totals(requests: list[Request], session_id: str | None) -> str:
    counts = Counter(request.outcome for request in requests)
    rows = [["Outcome", "Requests"]]
    rows += [[outcome.value, str(counts[outcome])] for outcome in Outcome]
    rows.append(["total", str(len(requests))])

    table = format_table(rows)
    if session_id and counts[Outcome.BLOCKED]:
        table += "\n\nBlocked requests have no session id, so all of them are included."
    return table


def format_groups(groups: list[Group]) -> str:
    rows = [GROUP_HEADERS]
    for group in groups:
        counts = [str(group.outcomes[outcome]) for outcome in Outcome]
        waited = f"{group.waiting:.0f}s"
        rules = ", ".join(sorted(group.rules)) or "none"
        rows.append(
            [group.name, str(group.asked), str(group.runs), *counts, waited, rules]
        )
    return format_table(rows)


def format_examples(groups: list[Group]) -> str:
    return "\n".join(f"- {group.name}: {group.example}" for group in groups)


def main() -> None:
    args = parse_arguments()
    try:
        requests = load_requests(args.log, args.since, args.until, args.session)
    except OSError as error:
        sys.exit(f"Could not read the log: {error}")

    groups = build_groups(requests)
    print("## Totals\n")
    print(format_totals(requests, args.session))
    print("\n## Commands\n")
    print(format_groups(groups))
    print("\n## Examples\n")
    print(format_examples(groups))


def timestamp_argument(value: str) -> datetime:
    parsed = parse_timestamp(value)
    if parsed is None:
        raise argparse.ArgumentTypeError(f"not an ISO-8601 timestamp: {value}")
    return parsed


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Summarise permission requests.")
    parser.add_argument("--since", type=timestamp_argument, required=True)
    parser.add_argument("--until", type=timestamp_argument)
    parser.add_argument("--session", help="main session id")
    parser.add_argument("--log", type=Path, default=DEFAULT_LOG)
    return parser.parse_args()


if __name__ == "__main__":
    main()
