---
name: review-permissions
description: Review permission log events at the end of an implementation and suggest permission-rule changes. Use after implementation work to identify rules worth adding or narrowing. Read-only; never edits the permission config.
---

# review-permissions — Suggest permission-rule changes

Review permission-log events and suggest rule changes. This skill **only suggests**; it must never edit permission config, logs, `AGENTS.md`, or the permission extension.

## Inputs

- Permission log (default): `~/.pi/agent/extensions/pi-permission-system/logs/pi-permission-system-permission-review.jsonl`.
- `--since <ISO-8601 UTC>`: required lower bound.
- `--until <ISO-8601 UTC>`: optional upper bound, so later work is not mixed in.
- `--session <id>`: optional main session id.
- `--log <path>`: optional log path override.

## How to run

Run this last. If any subagent is still running, or a review, fix or final
report is outstanding, finish that first.

1. Read the current permission rules (e.g. `~/.pi/agent/extensions/pi-permission-system/config.json`) without changing them.
2. Find this session's own file: the most recently changed top-level `.jsonl` in this project's folder under `~/.pi/agent/sessions/`. Its filename contains the UTC start time and the session id. Use them for `--since` and `--session`. In the filename the time uses dashes (`2026-12-28T21-21-12-024Z`); pass it as `2026-12-28T21:21:12Z`.
3. Launch one worker with `worktree: false` to run the summarizer and return its output:
   ```
   python3 /Users/benmiller/.pi/agent/skills/review-permissions/scripts/summarize_permissions.py --since <ISO-8601 UTC> [--until <ISO-8601 UTC>] [--session <id>] [--log <path>]
   ```
   The worker changes nothing. The script streams the JSONL log, skips broken/non-JSON lines and tolerates missing fields. The worker returns the summary and mentions the simplest-option choices the script makes, such as the `(no command)` fallback and raw `matchedPattern` values printed sorted and joined.
4. Compare the worker's summary with the current rules and present qualifying suggestions, blocked commands, and too-broad rules.
5. Ask which suggestions to apply. Only after the user's choice, have a worker make exactly those changes in one commit whose message lists each rule. Remind the user to reload Pi so the new rules take effect.

## Counting and classification

Per `requestId`, using **all** its events, count each request once, applying the classification order below:

- **Blocked**: event is `permission_request.blocked`.
- **Denied by me**: `decidedBy.kind` is `user` and the event ends in `.denied`.
- **Approved by me for the session**: `decidedBy.kind` is `user` and any event has resolution `approved_for_serving_session` or `approved_for_session`.
- **Approved by me once**: `decidedBy.kind` is `user`, with neither of those session resolutions. Never treat `resolution: approved` alone as once.
- **Automatic**: any event is `forwarded_permission.auto_approved` or `permission_request.session_approved`.
- Ignore `permission_request.infrastructure_auto_allowed`.
- Total runs = approved by me + automatic.

Session filter: include requests whose forwarded events have `targetSessionId` equal to `--session`, and direct requests with no `targetSessionId`; skip requests with a different `targetSessionId`. Blocked events have no session id; with `--session`, always include blocked requests even when `targetSessionId` is missing or different, and label blocked counts `session unknown` in totals and group output.

Only include requests at/after `--since` and (when given) at/before `--until`.

## Grouping (simpler rules, no shell parser)

For each request, parts are the `command` plus each entry in `otherAskingUnits`, without duplicates.

- If a part starts with `for`, `while`, `if`, `(`, `)`, `[`, `set`, or `exit`, or contains `&&`, `||`, `;`, `|`, or a newline outside quotes, put it in one **`combined, not analysed`** group; do not split it further.
- Otherwise the group name is the first word. For `git`, `nix`, `npm`, and `docker`, use the first two words; for `git -C <path>`, skip the path, including quoted paths with spaces using stdlib `shlex` tokenization (`git -C "<path with spaces>" <subcmd>` groups as `git <subcmd>`), not a shell parser.
- A request can appear in several groups, but totals count it once.

Group output includes times asked, approved by me once, approved by me for the session, automatic runs, total runs, denied/blocked, waiting time, raw `matchedPattern` exactly as in the log, and one full example.

Waiting time is from the first `permission_request.waiting` event to the first `permission_request.approved` or `permission_request.denied` event with `decidedBy.kind == "user"` (made by hand). Ignore `forwarded_permission.approved`/`denied` and rule approvals. Show waiting against the main `command` group only.

Order groups by `for this session` approvals first, then total runs, then waiting time.

## Simplest-option choices

- Requests with no `command` or `otherAskingUnits` parts fall back to the `(no command)` group; if they have no main command, their waiting time is attributed to `(no command)`.
- Window filtering uses each request's earliest valid event timestamp; requests with no parseable timestamp are skipped.
- Raw `matchedPattern` values are printed in the `Rule` column, sorted and joined, without truncation.
- Group examples use the earliest matching request part, printed in full.

## Suggestions

Consider every command approved by hand at least once that passes the safety rules. No limit on the number of suggestions. For each show:

- times asked
- total runs (approved by me + automatic)
- whether the user chose `once` or `for this session`
- time spent waiting

Order suggestions by `for this session` approvals first, then total runs, then waiting time.

If a command is read-only, suggest a narrow rule even if I approved it only once. List a one-off without a rule only if it isn't read-only or can't be made narrow.

Atomic rules: each suggested rule covers one command or subcommand only. Never suggest a rule for a whole loop or combined command.

## Safety rules

- Suggest `allow` only for read-only or easy-to-undo commands, using the narrowest pattern.
- Never suggest `allow` for pushing, `git reset --hard`, force deletes, `sudo`, reading secrets, network requests, `env`, `xargs`, or anything that runs other code (`bash -c`, `eval`, interpreters).
- Blocked commands with a safer alternative get a worker-instruction suggestion instead.
- Flag existing rules that are too broad.
- Last matching rule wins: state placement and check that the suggestion does not override a `deny`.
- Do not copy a session approval pattern straight into a permanent rule without narrowing it (e.g. `nix *` approved for a session should become narrower, such as `nix eval *`).

## Output

If nothing is worth changing, say so in one line. Otherwise present qualifying suggestions, blocked commands, and too-broad rules, then ask which suggestions to apply. Do not edit the permission config without the user's choice.
