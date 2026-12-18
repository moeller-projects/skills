# Git Stack — Status Report Template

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
  after a fetch.
- `review` is `rejected` if any vote is -10, `waiting for author` if any is -5, `approved` once the
  expected approvals (10 or 5) are in, and `no votes` otherwise.
- `checks` is the CI build of the layer branch for layers 2 to n, and `az repos pr policy list` for PR 1:
  `passing`, `failing`, `running`, or `none`.
- Fill `needs_user` before every landing step, every history rewrite, and every departure from the
  normal flow.
