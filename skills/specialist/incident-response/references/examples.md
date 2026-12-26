# Incident Response — Incident Still in Monitoring

## Unknown root cause, closed as monitoring

```text
status: monitoring
severity: SEV3

impact:
- Elevated dashboard latency (p95 4s vs 800ms) for EU users, 09:12Z–09:40Z

timeline:
- 09:12Z alerts — dashboard p95 above threshold, EU only
- 09:18Z on-call — declared SEV3; no deploys in window
- 09:25Z on-call — enabled query-result cache for EU dashboard (mitigation)
- 09:33Z monitoring — latency recovering
- 09:40Z monitoring — latency at baseline

mitigation:
1. Enabled the existing query-result cache flag for the EU dashboard (matching production grant; previous value recorded for rollback)
- recovery: unverified — latency reached 800ms baseline, but the observation window is incomplete; monitor p95 until below 1s for 30 minutes and alert on renewed symptoms

root-cause:
- unknown — no deploy, no traffic anomaly, no database saturation in the window

follow-ups:
- Investigate cache-miss storm hypothesis with 48h of query logs — owner: data team
- Add cache-hit-rate alerting — owner: platform team
- Re-review investigation and monitoring evidence before closure — owner: on-call

comms:
- Internal only; no external impact beyond latency
```
