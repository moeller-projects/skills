# Git Stack — Status Report Template

Complete current record, not a table to repeat in chat after every operation.
Human progress and final delivery follow the working agreement.

```text
stack: <topic>   trunk: <trunk>   remote: <remote>   step: build | review | landing | landed

layers (bottom first):
- 1  stack/<topic>/1-<concern>  PR !<id> -> <trunk>                     review: <state>  synced: n/a                 checks: <state>
- 2  stack/<topic>/2-<concern>  PR !<id> -> stack/<topic>/1-<concern>   review: <state>  synced: yes | needs ripple  checks: <state>
- 3  stack/<topic>/3-<concern>  PR !<id> -> stack/<topic>/2-<concern>   review: <state>  synced: yes | needs ripple  checks: <state>

next: <the single next action, with its exact command>
needs_user: <the decision the user must make, or none>
```

Rules:
- `synced` is `yes` when `git merge-base --is-ancestor origin/<lower layer> origin/<layer>` succeeds
  after a fetch, `needs ripple` on a verified non-ancestor result, and `unknown` when refs/evidence
  are unavailable.
- `review` is `rejected` if any vote is -10, `waiting for author` if any is -5, `approved` once the
  expected approvals (10 or 5) are in, and `no votes` when observed empty; unread state is `unknown`.
- `checks` is the CI build of the layer branch for layers 2 to n, and `az repos pr policy list` for PR 1:
  `passing`, `failing`, `running`, `none`, or `unknown — <evidence gap>`. Unread state is not passing.
- Fill `needs_user` only for an unresolved material choice or missing scoped grant. Use `none` for
  automatic safety checks and steps already covered by settled choices and matching grants.
