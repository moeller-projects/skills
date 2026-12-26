# Happy-Path Example — Operations

## Scenario

Team asks: "Add a liveness probe to the `api` Kubernetes deployment."

## Input Context

- Deployment: `api` in namespace `production`.
- App exposes `GET /healthz` returning 200 when ready.
- Current deployment has no probes configured.
- The request authorizes the scoped manifest edit and plan, not applying it. Commands below are planned; no runtime checks have been executed.

## Expected Output

```text
risk:
- Probe misconfiguration restarts healthy pods — medium / high
- Too-short initialDelaySeconds causes restart loop on slow startup — medium / medium

plan:
1. Add livenessProbe to api deployment manifest — engineer
2. Set initialDelaySeconds=30, periodSeconds=10, failureThreshold=3 — engineer
3. Apply to staging first: kubectl apply -f deploy/api.yaml -n staging — engineer
4. Verify pod stays Running for 5 minutes: kubectl get pods -n staging -w — engineer
5. Record the state to return to: the Git commit of the manifest that production runs now, and the current revision from kubectl rollout history deploy/api -n production --context prod-eu — engineer (human approval required for production access)
6. Compare the new manifest with production: kubectl diff -f deploy/api.yaml -n production --context prod-eu. Stop if it shows changes other than the probe — engineer (human approval required for production access)
7. Apply to production: kubectl apply -f deploy/api.yaml -n production --context prod-eu — engineer (human approval required)

checks:
- [ ] kubectl describe pod <api-pod> -n staging shows livenessProbe configured
- [ ] No CrashLoopBackOff events in kubectl get events -n staging for 5 min
- [ ] GET /healthz returns 200 from inside the pod: kubectl exec <pod> -- curl -s localhost:8080/healthz

rollback:
- Return to the recorded revision: `kubectl rollout undo deploy/api --to-revision=<recorded revision> -n production --context prod-eu` (human approval required). This restores only the Pod template, which is enough here because the probe is part of it.
- For a change outside the Pod template, such as replicas or strategy, apply `deploy/api.yaml` from the recorded Git commit instead.
- Revert the manifest change in Git too. Otherwise the next deployment adds the probe again.
- Don't apply a raw `kubectl get -o yaml` export. It holds server-set fields such as `resourceVersion`, and the API server can reject it as outdated.
- Recovery check: `kubectl rollout status deploy/api -n production --context prod-eu` and verify `/healthz` remains 200.

security:
- Probe endpoint /healthz must not expose internal state or secrets
- Restrict /healthz to cluster-internal traffic if not already done
```

## Why This Is Correct

- Risks stated before the plan.
- Staging-first approach reduces production blast radius.
- Production execution is gated per step, without requiring approval merely to draft the plan or apply the requested local manifest edit.
- The rollback target is recorded before the change, and the rollback says what it doesn't restore.
- Security note addresses the probe endpoint exposure.
