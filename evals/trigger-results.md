# First-turn skill selection

On 22 December 2026, Pi 1.10.0 with `openai-codex/gpt-6-luna` ran each of the [20 prompts](triggers.json) six times per catalog. Each trial used a fresh session. The three catalogs were interleaved. The only available tool could read fixture entrypoints. The run stopped after executing the first assistant turn's reads. The model never saw the expected skill or label.

| Catalog | Correct runs | Training prompts passed | Validation prompts passed |
| --- | ---: | ---: | ---: |
| [No skills](captures/empty.json) | 60/120 | 6/12 | 4/8 |
| [Previous](captures/old.json) | 107/120 | 10/12 | 8/8 |
| [Revised](captures/new.json) | 116/120 | 12/12 | 8/8 |

The previous catalog is `8da1219` with the malformed `test-strategy` description quoted. The revised catalog uses the names, descriptions and invocation settings from `5be7cd1`. Pi saw 36 and 31 model-invoked skills respectively. The [run record](captures/run.json) includes the prompt hashes and model.

A positive case passes when the target opened in at least half the runs. A near-miss passes when the target opened in fewer than half. A different skill or no read can satisfy a near-miss. This explains the no-skills control's 50% score. The revised catalog missed one brainstorming request (02a) and two test-planning requests (05a), and opened Git planning once for a direct commit (04b). Both catalogs scored 48/48 on the held-out runs. The observed improvement was confined to the training prompts.

This measures initial routing for one model and tool setup. It leaves later skill selection, answer quality and implementation behavior untested.

## Score the saved runs offline

Run from the repository root with the old revision available locally. Each capture maps prompt IDs to arrays of runs containing the names of skills opened. `--min-score` sets the minimum count of passing prompts out of 20 and exits 1 on a miss.

```sh
python scripts/check-triggers.py --empty --captures evals/captures/empty.json
python scripts/check-triggers.py --ref 8da1219 --captures evals/captures/old.json
python scripts/check-triggers.py --captures evals/captures/new.json --min-score 18
```

## Repeat the experiment

Use Bun with the Pi package version from CI and an authenticated model. This command checks the fixture loader, prompt construction and read tool locally. Remove `--dry-run` only with approval to send the prompts and visible catalog to the configured provider and consume quota for 360 sessions. Select a fresh output directory for each run.

```sh
bun scripts/capture-triggers.mjs --model openai-codex/gpt-6-luna --ref 8da1219 --runs 6 --include-empty --out evals/repeat --dry-run
```
