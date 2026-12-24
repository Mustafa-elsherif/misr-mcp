# Security

Report a vulnerability privately through [GitHub's advisory form](https://github.com/Mustafa-elsherif/misr-mcp/security/advisories/new).

An MCP server runs with the rights of the agent's host, so Misr is built to have nothing worth abusing:

- **No network, no files, no commands at answer time.** Tools read only the bundled JSON inside the package. The container runs as an unprivileged user and works with `--network none --read-only`.
- **Read-only tools**, annotated as such, with no side effects and the same answer to the same question.
- **Checked inputs.** Each call is checked against its schema: unknown keys, wrong types, booleans as numbers, NaN, out-of-range numbers, long strings and long lists are refused. Lines over 64 kB are refused unread. Unknown methods, tools and resources get JSON-RPC errors.
- **Data, not instructions.** Answers are numbers and fixed sentences; no text from outside the bundle reaches the agent.
- **Building the bundle** is a separate step: `scripts/build.py` calls one fixed HTTPS API with coordinates checked to lie inside Egypt, caps each answer at 20 MB and records its digest.
- **The pipeline**: actions pinned to full commits, no persisted checkout token, CodeQL, pip-audit and Dependabot.
