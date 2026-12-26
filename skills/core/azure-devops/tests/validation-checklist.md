# Azure DevOps — Validation Checklist

## Discovery Validation

- [ ] Name and description identify Azure DevOps tickets, PR threads and approved writes. Check GitHub as a near-miss.
- [ ] The workflow excludes deletion, PR completion and voting. Spec authoring stays with the receiving skill.
- [ ] Read instructions cover explicit PR URLs and locating a PR from the current local branch.

## Logic Validation

- [ ] Workflow distinguishes `work-item`, `pr-comments`, and `work-item-plus-pr-comments`.
- [ ] Missing PAT or identifiers produce blocker output.
- [ ] PR URL parsing is deterministic and limited to Azure DevOps URL shapes.
- [ ] The handoff contract names and field types are stable.
- [ ] Write actions are isolated to dedicated scripts.
- [ ] Write actions default to dry-run.
- [ ] Write execution requires `--confirm`.
- [ ] A PR description edited since the preview is never overwritten.
- [ ] A build counts for a PR commit only if it built that commit or its merge into the target. A build of a later commit on the source branch doesn't count.
- [ ] GET retries do not replay writes; ambiguous write failures provide unknown-outcome recovery.
- [ ] Literal current PAT and supported plain/bearer PAT forms are recursively redacted from emitted fields.
- [ ] Work-item comments follow continuation tokens and retain all pages.
- [ ] Work-item update requests include `api-version`, `$top`, and advancing `$skip`; empty, exact-page, and multiple-page fixtures retain every update exactly once.
- [ ] Combined mode preserves a successful source when the other source has a recoverable failure and marks the handoff partial; blockers remain fatal.
- [ ] Schema string patterns reject unsafe repository identifiers and traversal paths.
- [ ] Read-only resolution uses supplied inputs and checkout evidence before asking; unambiguous organization/project/repository values do not require routine confirmation.
- [ ] A single active PR from a complete, exact repository/source-branch match is selected and cross-checked without a confirmation round.
- [ ] Ambiguous remotes/candidates, conflicting explicit inputs, shorthand project inference, truncated results, and access failures retain targeted resolution/blocker handling; no arbitrary target or authentication switching occurs.

- [ ] Supported writes reuse a session approval for the same kind of action and target while retaining dry-run and `--confirm` safeguards.
- [ ] Automatic read identity resolution does not authorize writes, pushes, or remote execution.
- [ ] Credential-bearing remotes are piped to the parser, never passed in argv, and never echoed.
- [ ] Supported HTTPS, shorthand, SSH, and legacy remote shapes parse to decoded identifiers.
- [ ] Branch PR search sends a GET with encoded local branch, bounds `$top`, and sorts candidates.
- [ ] Comment type, commenter identities, PR creator identity, and draft flag survive flattening.
- [ ] Optional PR fields validate when present, and legacy handoffs without them still validate.
- [ ] Decoded remote identifiers with spaces/Unicode fetch PR comments and linked work-item details; encoded PR URLs still work without double-encoding.

## Edge Cases

- [ ] A bug with missing `System.Description` uses populated repro steps. When neither source provides text, keep the gap explicit.
- [ ] Markdown preserves generic types. HTML preserves table boundaries, images and link targets.
- [ ] An explicit PR URL overrides stale environment defaults. All four create scripts encode path segments exactly once.
- [ ] The linked draft preview includes the explicit target, `isDraft` and `workItemRefs`.
- [ ] Missing acceptance criteria is reflected in warnings.
- [ ] Deleted PR comments remain represented with deletion flags.
- [ ] Missing line anchors remain `null`.
- [ ] Partial fetches mark `normalization.status: partial`.
- [ ] General PR comment threads can be created without inline anchors.
- [ ] Inline PR comment threads require a file path and line.

## PR Thread Status Coverage

- [ ] Targeted fetching uses one fixed thread GET, no work-item lookups or raw disclosure; default handoffs/goldens remain unchanged.
- [ ] Canonical snapshots bind all target identifiers, preserve meaningful edit/deletion evidence, reject partial/malformed state, and normalize enum forms.
- [ ] Missing or cyclic parent references block status writes. Out-of-order replies to deleted or system parents remain valid without retaining system message text.
- [ ] Offline dry-runs require a complete local expected snapshot, expose exact status-only PATCH/fingerprint, and need no credentials.
- [ ] UTF-8, UTF-8 with BOM, and PowerShell UTF-16 snapshots produce the same canonical fingerprint.
- [ ] Confirmation requires the saved preview fingerprint. A replaced snapshot blocks before any HTTP even if it matches the latest conversation.
- [ ] Redaction-sensitive targets fail before HTTP without exposing their values. Verified repository GUIDs round-trip.
- [ ] URL identity cannot be redirected by target environment defaults; mixed/duplicate/unsafe arguments fail closed.
- [ ] Final pre-PATCH GET compares the conversation snapshot; injected reviewer activity causes zero PATCHes.
- [ ] All six status targets work; deleted/empty/system-only threads block; already-at-target is a no-op, not a causal success claim.
- [ ] PATCH is attempted once; read-back checks conversation and status; rejection, uncertain outcome, and failed verification retain accurate attempt state.
- [ ] A failed read-back leaves `status_observed` null and retains the original `status_before` and write outcome.
- [ ] Opt-in typed failures preserve all legacy transport behavior; no blind retries or broader credential requests occur.
- [ ] Caller previews reply and status grants separately, derives post-reply expectations only from the confirmed own reply, and selects recovery before routine skips.

## Validation Evidence

Run:

```text
python skills/core/azure-devops/tests/run-validation.py
```
