# Evidence for completion claims

1. State the claim precisely. Choose the smallest relevant test, build, lint, reproduction, read-back or direct inspection. A green build alone cannot demonstrate that a reported bug is fixed.
2. Check the exact reviewed state after its last relevant change. Include uncommitted inputs where applicable. Read the exit code and full result, including failures, skipped cases and warnings that qualify the claim.
3. Reuse attributable evidence only when revision, inputs, environment and scope still match. A new turn alone does not invalidate evidence. Recheck mutable external state when the workflow depends on freshness.
4. If a result is partial or stale, rerun the affected local check when in scope. State any remaining gap and its impact. Preserve explicit limits on execution.
5. Record an action separately from its verification. A successful merge followed by a failed build is still a merge. Approval to accept risk cannot turn an unrun check into a pass.

For a standalone verification request use the following fields. In another workflow supply them to its record without changing its status vocabulary.

```text
status: verified|unverified|failed
claim: <observable result and scope>
evidence:
- command: <actual command or inspection>
  result: <exit code where applicable, observation, revision and relevant inputs>
gaps:
- <unchecked behavior, reason and consequence, or none>
```

Use `failed` for an observed failure of the claimed check and `unverified` for missing or insufficient proof. Narrow a verified claim to the behavior actually covered.
