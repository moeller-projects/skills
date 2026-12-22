# Decision record example

```text
decision:
  context: Azure DevOps handoffs need a consistent contract on machines with only Python installed.
  decision: Validate the bundled schema in validate-handoff.py with a standard-library walker.
  reasoning: The walker reads the same schema as consumers. An external JSON Schema library
             would cover more keywords and require another installation step.
  tradeoffs: Each new schema keyword needs explicit support and regression cases.
             The walker makes no claim to full JSON Schema compliance.
  reuse_scope: Only the contract in azure-devops/assets/schemas/ado-openspec-handoff.schema.json.
```
