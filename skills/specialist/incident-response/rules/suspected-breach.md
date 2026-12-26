# Rule: Suspected Breach

> Impact: critical

## Description

A rollback, restart or rebuild can erase memory, local logs and changed files that show what an attacker did. Take a few minutes to save evidence, then contain the breach. Stopping ongoing damage still comes first.

## Apply When

- There are signs of unauthorized access, leaked credentials, stolen data or tampering.

## Checks

1. Decide whether waiting lets damage continue, such as data still leaving the system. If so, contain first and record in the timeline which evidence may be lost.
2. Otherwise save evidence before changing the system. Export access, audit and application logs that could rotate, and take a disk or volume snapshot. Take a memory capture if the team has a tool for it. Record who saved what, when and where. Keep the copies where the affected accounts can't change them.
3. Contain with the least destructive approved action. Isolate the host from the network instead of deleting it, and revoke sessions, tokens and keys. You can revoke several credentials together, because an attacker can switch between them.
4. Tell the security contact right away. If personal, payment or customer data may be affected, also tell the legal or privacy contact, because reporting deadlines can start when the breach is discovered. Don't decide yourself whether the law requires a report.
5. Share details only in a restricted channel that the attacker is unlikely to read. Keep secrets and stolen data out of the timeline.
6. Restore from a state that predates the first sign of access. A rollback of the last deployment doesn't remove an attacker.

Production access, snapshots and revocations need approval as in every incident.

## Anti-Pattern

Redeploying a compromised server at once, and finding out later that its logs were the only proof of which records were read.
