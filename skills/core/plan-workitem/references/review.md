# Reviewing the plan

Use a fresh reviewer with no session history when the harness and user permit it. Otherwise make a separate pass yourself, reading the saved files rather than relying on memory, and record it as `not independent`. Never ask for approval just to substitute one for the other.

Give the reviewer the absolute workspace path, the base commit, the artifact paths and the work-item source. The reviewer changes nothing and runs no builds or tests.

## Criteria

- Check the spec against the validation checklist in `spec-writing`.
- Check the task graph against the validation checklist in `task-planning`.
- Check that each task which consumes an interface agrees with the task that produces it.
- Check that the spec, task graph and any derived OpenSpec checklist say the same thing.

Each finding needs an ID, a file location and a concrete example of what would go wrong. A finding is a blocker if following the plan would build the wrong behavior, omit a requirement or leave a criterion untestable. Record anything else as minor and carry on.

## Rounds

A round passes with no open blocker. Fix blockers and review the changed artifacts again, for up to three rounds. After the third, put each task that still depends on a blocker under `blocked_tasks` and surface the finding.
