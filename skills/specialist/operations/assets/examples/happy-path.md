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
5. Preserve production before applying: kubectl get deploy api -n production --context prod-eu -o yaml > api-backup.yaml — engineer (human approval required for production access)
6. After the backup succeeds, apply to production: kubectl apply -f deploy/api.yaml -n production --context prod-eu — engineer (human approval required)

checks:
- [ ] kubectl describe pod <api-pod> -n staging shows livenessProbe configured
- [ ] No CrashLoopBackOff events in kubectl get events -n staging for 5 min
- [ ] GET /healthz returns 200 from inside the pod: kubectl exec <pod> -- curl -s localhost:8080/healthz

rollback:
- Restore preserved manifest artifact: `kubectl apply -f api-backup.yaml -n production --context prod-eu` — deployment `api`, cluster context `prod-eu`, namespace `production`.
- Recovery check: `kubectl rollout status deploy/api -n production --context prod-eu` and verify `/healthz` remains 200.

security:
- Probe endpoint /healthz must not expose internal state or secrets
- Restrict /healthz to cluster-internal traffic if not already done
```

## Why This Is Correct

- Risks stated before the plan.
- Staging-first approach reduces production blast radius.
- Production execution is gated per step, without requiring approval merely to draft the plan or apply the requested local manifest edit.
- Rollback includes the preservation artifact.
- Security note addresses the probe endpoint exposure.
