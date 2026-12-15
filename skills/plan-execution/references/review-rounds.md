# Review Rounds

Procedure for step 7's whole-branch review. Adapted from the task-to-pr review loop of DietrichGebert/ponytail (MIT). `pr-review`'s `blocker` and `major` findings are the critical and important findings this loop fixes.

## Reviewer independence

Use, in order: a fresh reviewer subagent that receives no session history; a new headless run of the agent CLI given only the brief below; inline review recorded in the ledger and output as `not independent`. A forked context that carries this session is not fresh.

## Reviewer brief

> Review the branch at `<workspace path>`: diff `<recorded base SHA>..HEAD` against the spec at `<spec path>`. This is review round `<N>`. Change no code and run nothing that writes.
> Apply `pr-review`, including its `rules/blast-radius.md`, and return only its output block. Every defect needs a concrete case.
> These decisions are made; report one again only with a new concrete case: `<ledgered decisions, or none>`.

## Judge every finding

- **Real:** `blocker` and `major` get a focused fix commit that names the finding ID; `minor` and `nit` go to the ledger.
- **False positive:** prove it with a concrete case from the code; ledger `Decision: <finding> — false positive — <case>`.
- **Intended:** cite the spec clause, acceptance criterion, or earlier ruling; ledger `Decision: <finding> — intended — <source>`.

Do not accept a finding because it was written down, and do not reject one because it is extra work. When intent cannot be settled from the spec, ledger, or repository, ask that one question and continue with the rest.

## Stop

Stop when a round reports no `blocker` or `major` finding. After three rounds with such findings still open, stop and surface them with the round history; further rounds need the user's decision.
