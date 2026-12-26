# Auth and Safety

- Git remote URLs can embed credentials. Pipe a remote URL directly to `parse-git-remote.py`; never place it in command arguments, logs, or output.
- Read `AZURE_DEVOPS_PAT` from the environment. Never echo it, place it in generated artifacts, or persist it in examples. Redact the literal current PAT and supported bearer/plain PAT forms recursively from every emitted field and write response.
- Read flows use GET requests only; GET retries are bounded.
- Write flows are limited to dedicated scripts for creating work items/comments/PRs/PR comments, changing a PR's description or work-item link, and changing one snapshot-bound PR thread status. An HTTP 4xx answer other than 408 or 429 means Azure DevOps rejected the write, and the error carries its reason. An answer that isn't a JSON object, such as a sign-in page, leaves the outcome unknown. A transport/server failure on a write is never replayed because its outcome is unknown; use the status helper's GET reconciliation or inspect ADO before retrying other writes.
- Every write script defaults to dry-run and requires `--confirm` before network mutation.
- Run the scripts with Python 3.9+; they use only the standard library.
- Do not include raw thread payloads unless the caller explicitly requests them; even then, redact recursively.
- If required input or authentication is missing, return structured blocker output rather than attempting a degraded network call.
- Partial combined fetches preserve the successful source and emit a partial handoff with missing source fields and warnings; input/auth blockers remain fatal.
- PAT scopes should be least-privilege: Work Items read/write for work item creation, Code read/write for pull request and PR comment creation and PR descriptions. Linking a work item to an existing PR needs Work Items read/write. Reading build results needs Build read (`vso.build`). For status updates, `references/write-actions.md` records the documented OAuth scope names and PAT mapping caveat; do not broaden credentials automatically.
- Status changes need their own approval. An approved reply doesn't cover them. Use the snapshot preconditions, read-back, and unknown-outcome rules in `references/write-actions.md`; resolution may unblock existing merge automation.
