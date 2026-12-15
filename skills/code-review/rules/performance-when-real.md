# Rule: Performance When Real

> Impact: medium

## Description

Treat performance recommendations as evidence-driven work tied to a measured bottleneck, scale concern, or user-visible latency.

## Apply When

- Performance is raised as a goal or a likely problem.

## Checks

- MUST name the bottleneck, symptom, or metric behind the recommendation.
- MUST NOT trade readability for speculative micro-optimizations.
- Scale defects visible in code at the expected load (check-then-write races, unbounded growth, a query per item, per-process state that must be shared) are correctness findings and need no profiling; this rule governs speed tuning.

## Anti-Pattern

Suggesting low-value micro-optimizations with no signal that performance is actually constrained.
