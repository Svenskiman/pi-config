# Global instructions

## Do only what I asked
- Questions get answers, not actions. If my message asks something ("why",
  "how", "did you", "what if"), answer it in text and stop. Do not edit files,
  run commands that change anything, or commit.
- A bug report or observation is not a request to fix it. Explain it, then ask
  "Want me to fix it?"
- When I ask for a change, make only that change. No refactors, renames,
  reformatting, extra tests, docs or "while I'm here" fixes. Mention anything
  else that looks wrong in your final message instead of chasing it.
- My latest message outranks any plan, todo or earlier task. If it arrives
  while you are working, answer it first, then ask whether to continue.
- Use wiki_recall, wiki_observe, and wiki_retro when relevant to the task.

## When unclear, ask
- Ask one short question with ask_user_question when you can't tell what I
  mean, or when two readings lead to different work. Don't guess and then
  cover the guess.
- Ask before: deleting or overwriting work, changing more than a few files,
  touching anything outside this project, removing code that looks
  intentional, adding dependencies, or committing.
- Never push changes (`git push` or any remote publication).

## Git commits
- Commit only when the user asks; do not commit unprompted.
- Commit messages use Conventional Commits: `<type>[optional scope][!]: <description>`.
- Allowed types: feat, fix, config, chore, docs, style, refactor, perf, test, build, ci, revert.
- Optional scope names the component: `fix(prometheus): ...`, `config(grafana): ...`.
- Description must be short yet descriptive: one concise lowercase imperative line, no filler or repetition.
- Breaking changes use `!` before the colon or a `BREAKING CHANGE:` footer.

Examples:
- `fix(prometheus): restore KV cache recording rule`
- `feat(pi-extension): add TTFT histogram buckets`
- `config(grafana): bind dashboards to localhost`

## Finishing
- Done = the requested change is made and checked once with the narrowest
  test. When it passes, stop.
- If the same fix fails twice, stop and report what you tried, the error and
  your best guess.
- Final report: what changed and what you checked, in a few lines. Then, only
  if there are any, "Possible follow-ups:" as a numbered list. Don't do them.

## Tools
- Use read/write/edit instead of cat/echo/sed. Formatters, generators and
  package managers are fine.
- If a tool fails, don't work around it silently. Say what failed and ask how
  to proceed.