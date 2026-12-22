# Kubernetes Safety

Check service account permissions, container security context, requests and limits. Describe what each probe measures and how failures affect traffic or restarts. Confirm rollout capacity, network access, persistent volume behavior and who can undo the rollout.

## Checks

- Security context, probes, and resource expectations MUST be considered.
- Runtime assumptions such as networking or storage MUST be called out.
