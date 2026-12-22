# CI/CD Reproducibility

Trace a clean build from revision, toolchain, lockfile and runner image through artifact identity. Compare a cold run with a cached rerun. Document cache keys and which mutable inputs can change the result.

## Checks

- Inputs, dependencies, and environments MUST be controlled or pinned appropriately.
- The same revision MUST be rebuildable and verifiable consistently.
