---
name: bombadil-ui-testing
description: Find UI bugs with Bombadil, Antithesis' property-based testing tool for web and terminal UIs. Covers writing TypeScript specifications, running fuzz campaigns, and reproducing and shrinking failures, and ships a harness that tests single Angular components in isolation (Storybook stories too) with control over inputs, response order and mount/unmount. Use when the user mentions Bombadil, fuzzing or monkey-testing a UI, property-based or generative UI tests, or hunting race conditions, stale responses, leaks or invalid states in a component, or wants to test an Angular component beyond hand-written examples, or fuzz a TUI or CLI, even if they do not name the tool. Not for fixed Playwright or Vitest scripts, or for property tests of pure functions.
license: MIT
compatibility: Needs Bombadil 0.9.0 from npm on macOS arm64, Linux or WSL. Browser targets need Chrome or Chromium. The Angular harness needs Node 20 or newer and the Angular CLI.
metadata:
  title: "Bombadil UI Testing"
  version: "1.0.0"
  summary: "Find UI bugs with property-based fuzzing of web and terminal UIs, including single Angular components in isolation."
  invocation: "model"
---

# Bombadil UI testing

Bombadil drives a running UI with random actions and checks properties after every step. You describe what must always hold (properties) and what can be done (action generators). Bombadil finds the sequences and input values that nobody would write by hand.

Everything here was verified with Bombadil 0.9.0, Angular 22.3 and 19.2, and Storybook 11.1. The tool is pre-1.0 and breaks things in minor releases, so check `npx bombadil --version` first.

## References

- The installed version carries its own guides. They match the binary, so print the one you need and let it win where this skill disagrees: `npx bombadil skill show fuzzing`, `writing-specifications` or `investigating-failures`. One known error in 0.9.0: terminal `test` exits with 2 on a violation, not 1.
- `references/specifications.md`: before writing or reviewing a specification. API shapes, what the default actions reach, property patterns, terminal apps.
- `references/angular-components.md`: to test one Angular component, or Storybook stories, in isolation.
- `scripts/setup-angular.mjs`: run it in an Angular CLI workspace to install the harness below as `bombadil/`. Start with `--dry-run`.
- `tests/run-validation.py`: run it after you change a script or template of this skill. It needs Node 24, but no browser.

### Harness files

The setup script copies these. Open one only for the reason given:

| File | Read or change it when |
| --- | --- |
| `assets/angular/run.mjs` | You run campaigns, or serve the build to reproduce and shrink |
| `assets/angular/harness/providers.ts` | The component needs the app's locale, icons or change detection mode |
| `assets/angular/harness/scenario.ts` | You write a scenario and need its type or `expose()` |
| `assets/angular/harness/deferred.ts` | You replace a service to control the order of its answers |
| `assets/angular/harness/leftovers.ts` | The leak check reports something, and you need to know what it counts |
| `assets/angular/harness/main.ts`, `assets/angular/harness/index.html` | A scenario does not mount |
| `assets/angular/scenarios/index.ts` | You add a scenario, which has to be listed there |
| `assets/angular/specs/lifecycle.ts`, `assets/angular/specs/story.ts` | You need the properties that run for every scenario or story |
| `assets/angular/specs/lib/harness.ts` | A specification reads scenario state or calls its actions |
| `assets/angular/specs/lib/controls.ts` | You need actions for controls that the defaults miss, also without Angular |
| `assets/angular/tsconfig.json`, `assets/angular/tsconfig.harness.json` | Type-checking or the build cannot resolve a file |

## Workflow

1. **Choose the target.** Use a local or disposable environment: random actions submit forms, delete records and send requests. A fuzzed terminal program receives random keys, so never fuzz a shell, or a CLI that acts on real files. For one Angular component, set up the harness first.
2. **Ground each property in a contract**: documentation, visible text, an existing test, or an ordinary expectation such as "a total equals the sum of its lines". Write one contract per export, because violations are reported by export name.
3. **Check reach before you trust a green run.** List the controls that were offered, and count the interesting states in the traces. Both commands are below.
4. **Fuzz with many short runs.** Short runs give short traces, and those shrink quickly.
5. **Triage.** Read the states before the violation first, because the property can be wrong just as well as the UI. Then reproduce and shrink.
6. **Fix, and run the campaign again.** Then turn the shrunk steps into an ordinary regression test in the project's own suite, because traces stop replaying when the UI changes.

Report each finding with the violated property, the shrunk steps, the cause and the reproduction rate. Say which states the campaign did not reach. A green campaign is not proof.

If Bombadil is not installed, ask before you add the dependency. Ask as well before you run `scripts/setup-angular.mjs`, which changes `angular.json` and `.gitignore`; show its `--dry-run` output. A request that already covers these steps is enough.

```sh
npm install --save-dev @antithesishq/bombadil     # macOS arm64 and Linux only; on Windows use WSL or Docker
mkdir -p out                                      # Bombadil does not create it

npx bombadil browser test --headless --time-limit 30s --output-path out/check.bin http://localhost:4200 spec.ts
npx bombadil browser fuzz --headless --no-screenshots --chrome-virtual-time-policy PauseIfNetworkFetchesPending \
  --exit-on-violation --parallelism 4 --time-limit-fuzz 2m --time-limit-run 15s \
  --output-path out/run.bin http://localhost:4200 spec.ts          # writes out/run-0.bin, out/run-1.bin, ...

# Reach: which controls could be clicked? Run once with --action-templates reach.jsonl, then:
jq -r '.template | objects | .Click // empty | .fingerprint | [.tag, .role, .accessible_name, .text_content] | @tsv' reach.jsonl | sort -u
# Reach: how often did the cell `const tags = extract(...)` have each length? The last record has no .metadata.
npx bombadil trace out/run-0.bin --json | jq -r 'select(.metadata) | .metadata.snapshots[] | select(.name == "tags") | .value | length' | sort | uniq -c

npx bombadil trace out/run-3.bin --json | jq -c 'select(.metadata.violations | length > 0) | [.index, .metadata.action]'
npx bombadil browser inspect --no-open out/run-3.bin               # web view, port 1073
npx bombadil browser test --headless --no-screenshots --chrome-virtual-time-policy PauseIfNetworkFetchesPending \
  --reproduce out/run-3.bin --output-path out/replay.bin http://localhost:4200 spec.ts
npx bombadil browser shrink --headless --no-screenshots --chrome-virtual-time-policy PauseIfNetworkFetchesPending \
  --parallelism 4 --time-limit 2m --trace out/run-3.bin --output-path out/shrunk.bin http://localhost:4200 spec.ts
```

Repeat every target and browser option of the original run when you reproduce or shrink, but leave out `--time-limit` and `--exit-on-violation` with `--reproduce`. Exit code 2 means that the violation came back; a replay that diverges is an error, not a fix. If a trace violates several properties, `shrink` needs `--property <export name>`. Add `--no-sandbox` in containers or as root. Set `CHROME` if the browser is not on the `PATH`. Leave out `--quest-*` and `--goal`: they belong to a separate service, and `--quest-upload` sends traces to it.

| Exit code | Meaning |
| --- | --- |
| 0 | No violation |
| 1 | Error, including a bad command line |
| 2 | At least one violation |
| 101 | Bombadil panicked, often because of an invalid `Regexp` |

## Traps

All of these were reproduced with 0.9.0.

**Green, although nothing was checked**

- `eventually(...)` without `.within(...)` never fails. Neither does one whose deadline lies after the end of the run, so keep `--time-limit-run` well above the longest deadline.
- A specification that exports no property ends after the first state with exit code 0.
- The default actions type only into text, email, number and textarea fields. They never open a `<select>` or a `role=combobox` such as `mat-select`. `assets/angular/specs/lib/controls.ts` covers the rest and works for any web UI.
- A custom action that throws is only logged at info level. Run once with `RUST_LOG=info`.
- `noHttpErrorCodes` looks at the page's own response. A failing `fetch` stays invisible unless the app logs an error.
- Service workers are bypassed while scripts are instrumented, so MSW mocks do not answer. Pass `--instrument-javascript ''`.

**The run dies**

- `no actions available`: some state offered nothing to do. The defaults wait only once in a row, which a slow-starting app outlasts. Always include `actions(() => ["Wait"])` with a small weight.
- An extractor threw, or returned `undefined`. The first state is usually captured before the framework has rendered, so return `null` and handle it in every property.
- `.implies()`, `.and()` and `.or()` evaluate both sides, so a null check on the left does not protect the right. Use `if (x === null) return true;` inside a single thunk instead.
- `trace already exists`, or all fuzz workers failed to initialize: use a fresh `--output-path`.

**The replay diverges**

- Timers in the app, such as a debounce, race against the replay. `--chrome-virtual-time-policy PauseIfNetworkFetchesPending` raised successful replays from 1 in 3 to 3 in 3. The reproduce command that Bombadil prints leaves this option out, so add it. Avoid `Advance`: it also fires timeouts of requests that are still loading.
