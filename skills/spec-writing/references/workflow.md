# Workflow

## Default Flow

1. Read the goal, settled scope, constraints, and stakeholders; do not reconfirm supplied decisions.
2. Resolve remaining material behavior, audience, term, and scope decisions through `clarify-change`, then convert the request into requirements and acceptance criteria.
3. Review ambiguity, policy gates, and source coverage automatically. A draft can show unresolved items; it is not implementation-ready while in-scope decisions remain open.
4. Apply requested targeted revisions under `workflow-authorization`, preserving user changes and the baseline/diff trail; require matching authority for an unrequested wholesale replacement.
5. If `output_format=openspec`, serialize the completed spec into an OpenSpec proposal folder shape and delta files.

## ADO Handoff Flow

1. Validate the handoff JSON — confirm it is well-formed and `producer` is `azure-devops`.
2. Extract `work_item.title`, `work_item.description`, and `work_item.acceptance_criteria` as the primary inputs.
3. Extract `pr_comments[].content` as review context only — list it under Review Context in the spec, never under requirements.
4. Use `work-item-alignment` to establish source identity, authority, completeness, and traceability. The handoff does not automatically settle every scope or stakeholder decision; continue Default Flow using only supported inputs.
5. If acceptance criteria are missing, inspect the available source or report them unavailable; do not invent criteria. Use `clarify-change` for remaining owner decisions and keep dependent readiness blocked.

## Fast Path

1. Write the goal, scope, and top requirements.
2. Add minimum acceptance criteria and unresolved questions.


## OpenSpec Serialization Flow

1. Keep the same authored requirements and acceptance criteria from the base spec (do not rewrite intent).
2. Emit proposal artifacts in OpenSpec shape (`proposal.md`, `.openspec.yaml`, `specs/<capability>/spec.md`).
3. Map requirement deltas to OpenSpec headers (`ADDED`, `MODIFIED`, `REMOVED`, `RENAMED`).
4. Validate against `rules/openspec-format.md` and `references/openspec-format.md`.
