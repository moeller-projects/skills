# Entrypoint Detection

Start at a launch command, package manifest, workflow trigger or registered handler. Resolve wrappers to the first application-owned code. Record the command's working directory, inputs and runtime. Label discovered commands as unexecuted unless actually observed.

## Checks

- Include startup scripts, package entry points, workflows, or handlers that initiate execution.
- Distinguish primary entry points from helper modules.
