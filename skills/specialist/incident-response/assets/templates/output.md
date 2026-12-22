# Incident Response — Output Template

```text
status: investigating | mitigated | monitoring | resolved
severity: SEV1 | SEV2 | SEV3

impact:
- <who is affected, how, since when>

timeline:
- HH:MMZ <actor> — <action/observation>

mitigation:
1. <what was done or remains proposed, with execution grant/rollback reference>
- recovery: verified|unverified|unresolved — <observed metric, baseline/threshold, window, or exact gap>

root-cause:
- trigger: <what started it>
- root cause: <why it broke>
- contributing: <why it got big>

follow-ups:
- <action> — owner: <team/person>

comms:
- <what was communicated, where>
```

Rules:

- `status` and `severity` come first, always.
- Timeline entries are UTC; reconstructed entries are marked `(est.)`.
- `root-cause:` may say `unknown` — never invent one.
- Every follow-up has an owner.
- `resolved` requires verified recovery evidence; approval cannot waive unresolved symptoms or unrun checks. Unknown root cause remains `monitoring` with a monitoring rule and owned investigation.
- Update this record after status changes; compose primitive decisions/authorization/evidence here rather than requiring multiple exact output blocks.
