# Codebase Onboarding — Output Template

## Default (repo_map + entrypoints + conventions + hotspots + agent_artifacts)

```text
repo_map:
- <domain or package> — <one-line description of responsibility and observed scope>

entrypoints:
- <file or command> — <why it matters and kind>

conventions:
- <area> — <observed rule or pattern with concrete source>

hotspots:
- <file or area> — <concrete reason it is high-change or high-risk>

agent_artifacts:
- <artifact name> — <what it contains and how to use it>
```

## Compact (same contract, fewer entries)

```text
repo_map:
- <repo or package> — <stack and structure summary>

entrypoints:
- <main entry point> — <what it starts>

conventions:
- build/test/lint — <source-inspected commands, observed results if supplied, or "unavailable">

hotspots:
- <top file or area> — <why it matters first>

agent_artifacts:
- <artifact> — <how it accelerates onboarding>
```

## Rules

- State inaccessible paths explicitly; do not silently skip them.
- Base conventions only on observed patterns, not assumptions.
- Hotspots must have a concrete reason (high churn, cross-cutting, critical path).
- Point to immediately usable observed artifacts; do not silently create persistent docs or execute discovered commands (`workflow-authorization`).
- Resolve material target/audience/term decisions through `clarify-change`; label remaining evidence gaps rather than fabricating a complete map.
