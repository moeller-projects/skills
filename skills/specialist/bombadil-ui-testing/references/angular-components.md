# Testing one Angular component

Bombadil needs a URL, so the component gets a small page of its own. Inside that page the specification controls everything around the component: its inputs, the answers of its services, and its lifetime.

Contents: [Isolation](#choose-the-isolation) · [Setup](#setup) · [Synchronous component](#a-component-with-inputs-and-outputs) · [Asynchronous component](#a-component-that-loads-data) · [Variations](#variations) · [Contracts](#contracts-worth-checking) · [Angular facts](#angular-facts) · [Storybook](#storybook) · [CI](#ci)

## Choose the isolation

| Option | Use it when | Cost and limits |
| --- | --- | --- |
| **Harness**: an extra build configuration with its own entry point | The component has state, loads data, or holds listeners. This is the default choice | One scenario file per component. Gives control over inputs, response order, and mount/unmount |
| **Storybook**: the `iframe.html` page of a story | Stories exist already | No harness code, but no control over response order. Good for a broad sweep |
| **The running app** | The contract involves routing, several pages, or the real backend | Long paths to the component, slow replays, side effects |

Keep Vitest component tests for known cases. Bombadil adds the sequences and values nobody listed. Test one component per page: with virtual time, a page with 16 widgets replayed in one of two attempts, single components in every attempt.

## Setup

```sh
node <skill>/scripts/setup-angular.mjs --dry-run     # in the workspace root; --project <name> if there are several
node <skill>/scripts/setup-angular.mjs
npm install --save-dev @antithesishq/bombadil
```

The script copies `assets/angular/` to `bombadil/`, adds a `bombadil` configuration to the build and serve targets, and writes providers that fit the installed Angular version. Files that already exist in `bombadil/` are kept, `angular.json` and `.gitignore` are extended. It was tested with Angular 22 and with Angular 19, using the esbuild and the webpack builder.

For Nx, copy the folder by hand, set `extends` in `tsconfig.harness.json` to the app's tsconfig, and add this to the build target in `project.json`:

```json
"bombadil": {
  "browser": "bombadil/harness/main.ts",
  "index": "bombadil/harness/index.html",
  "tsConfig": "bombadil/tsconfig.harness.json",
  "outputPath": "dist/bombadil",
  "baseHref": "/",
  "optimization": false,
  "sourceMap": true
}
```

If the app renders on a server, also set `"server": false` and `"ssr": false`, then `"outputMode": "static"` if the app sets `outputMode`, or `"prerender": false` if it sets `prerender`. The script does this by itself.

| File | Role |
| --- | --- |
| `harness/providers.ts` | What every component needs. Mirror the app: change detection mode, locale, translations, icons |
| `harness/main.ts` | Opens `/?scenario=<name>`, mounts and unmounts it |
| `harness/scenario.ts` | The `Scenario` type, and `expose()` to share facts and actions with the specification |
| `harness/deferred.ts` | A queue of unanswered requests for fake services |
| `harness/leftovers.ts` | Counts global listeners, intervals and overlays |
| `scenarios/<name>.scenario.ts` | Yours: a host component that renders the component under test. Also list it in `scenarios/index.ts` |
| `specs/<name>.ts` | Yours: the properties of that component. Optional |
| `specs/lifecycle.ts` | Runs for every scenario: it mounts, no errors, and nothing left behind after unmounting. Keep `--run` above 10 seconds, or the mount check cannot fail |
| `specs/lib/` | `interactions`, `scenarioState`, `call`, `wait` |
| `run.mjs` | Serves the build and fuzzes every scenario. Prints the shrink command for each finding |

```sh
npx tsc -p bombadil                                  # type-checks the specifications
npx ng build --configuration bombadil
node bombadil/run.mjs quantity-stepper               # without a name: every scenario
node bombadil/run.mjs --serve                        # only serves, for reproduce, shrink and a look in the browser
```

Styles, assets and polyfills come from the app's own build options. While you write a scenario, `npx ng serve --configuration bombadil` works as a target too.

## A component with inputs and outputs

```typescript
// bombadil/scenarios/quantity-stepper.scenario.ts
@Component({
  imports: [QuantityStepper],
  template: `<app-quantity-stepper [min]="min()" [max]="max()" [(value)]="value" />`,
})
class QuantityStepperScenario {
  readonly min = signal(1);
  readonly max = signal(5);
  readonly value = signal(1);

  constructor() {
    expose({
      state: () => ({ min: this.min(), max: this.max(), value: this.value() }),
      actions: { setMax: (max: number) => this.max.set(max) },
    });
  }
}

export const scenario: Scenario = { component: QuantityStepperScenario };
```

`state()` returns what the parent sees, as JSON. That allows the strongest kind of check: the DOM against the value that the component emitted.

```typescript
// bombadil/specs/quantity-stepper.ts
import { always } from "@antithesishq/bombadil";
import { extract, weighted } from "@antithesishq/bombadil/browser";
import { interactions } from "./lib/controls.ts";
import { scenarioState, wait } from "./lib/harness.ts";
export { noConsoleErrors, noUncaughtExceptions, noUnhandledPromiseRejections } from "@antithesishq/bombadil/browser/defaults/properties";

const model = scenarioState<{ min: number; max: number; value: number }>();
const field = extract((state) => {
  const input = state.document.querySelector<HTMLInputElement>("app-quantity-stepper input");
  return input && { value: input.value, focused: state.document.activeElement === input };
});

export const explore = weighted([[95, interactions], [5, wait]]);

// Contract: the emitted value never leaves [min, max], however it was entered.
export const valueStaysWithinLimits = always(() => {
  const m = model.current;
  return m === null || (m.value >= m.min && m.value <= m.max);
});

// Contract: once the user has left the field, it shows the value that the parent received.
export const fieldShowsValue = always(() => {
  const m = model.current;
  const f = field.current;
  return m === null || f === null || f.focused || f.value === String(m.value);
});
```

On a 20-line stepper these two found a missing clamp, a decimal that slipped past the clamp and allowed one step too many, and a field that kept the rejected text. The last one is typical for Angular: clamping 99 to the current maximum leaves the signal unchanged, so nothing is rendered again.

## A component that loads data

Replace the service with one that never answers by itself. Bombadil then decides which request is answered, when, and whether it fails. The order becomes part of the recorded run, so a race replays and shrinks.

```typescript
// bombadil/scenarios/product-search.scenario.ts
@Injectable()
class DeferredProductApi extends ProductApi {
  readonly requests = new Deferred<string, Product[]>();

  override search(query: string): Observable<Product[]> {
    return this.requests.add(query);
  }
}

@Component({ imports: [ProductSearch], template: `<app-product-search />` })
class ProductSearchScenario {
  constructor() {
    const { requests } = inject(ProductApi) as DeferredProductApi;
    expose({
      state: () => ({ pending: requests.pending(), latest: requests.latest }),
      actions: {
        respond: (index: number) => requests.respond(index, (query) => [{ id: query, name: `Result for ${query}` }]),
        fail: (index: number) => requests.fail(index),
      },
    });
  }
}

export const scenario: Scenario = {
  component: ProductSearchScenario,
  providers: [{ provide: ProductApi, useClass: DeferredProductApi }],
};
```

```typescript
// bombadil/specs/product-search.ts (excerpt)
const api = scenarioState<{ pending: string[]; latest: string | null }>();

const answers = actions(() => (api.current?.pending ?? []).map((_, index) => call("respond", index)));
const failures = actions(() => (api.current?.pending ?? []).map((_, index) => call("fail", index)));

export const explore = weighted([[60, interactions], [30, answers], [5, failures], [10, wait]]);
```

With the property `latestRequestWins` from `specifications.md`, this finds a `mergeMap` that should be a `switchMap` in about five seconds and shrinks it to a handful of steps: type, type more, answer the newer request, then the older one.

Let the answer name its request, as `Result for ${query}` does. Otherwise a stale answer looks like a correct one.

**`HttpClient` and `httpResource`.** Keep the component's real service and defer at the interceptor:

```typescript
const http = new Deferred<HttpRequest<unknown>, HttpEvent<unknown>>();

// state:   pending: http.pending().map(({ url }) => url)
// respond: http.respond(index, ({ url }) => new HttpResponse({ body: bodyFor(url) }))
// fail:    http.fail(index, new HttpErrorResponse({ status: 503 }))
providers: [provideHttpClient(withInterceptors([(request) => http.add(request)]))],
```

## Variations

- **Inputs that change over time.** Offer them as actions: `actions(() => [1, 5, 99].map((max) => call("setMax", max)))`. This finds state that is only initialized once.
- **Form controls.** Bind a `FormControl` in the host: `<app-tag-input [formControl]="control" />`. Expose its `value` and `disabled`, and offer `reset`, `disable` and `enable` as actions.
- **Limits and duplicates.** Random text rarely hits them. Lower the limit in the scenario, and add a generator with a tiny alphabet next to `interactions`, such as `{ Regexp: "[aAbB ]{1,2}" }` followed by Enter.
- **`routerLink` or `Router`.** Provide `provideRouter([{ path: '**', component: Blank }])` and `provideLocationMocks()` from `@angular/common/testing`. The address bar then keeps its `?scenario=` parameter. Expose `router.url`.
- **Components in an NgModule.** Import the module in the host component.
- **Dialogs.** Let the host open them through the real service. Overlays render outside the component, so query `state.document`, not the host element.
- **Several setups.** Write one scenario file for each, such as `product-search-empty`.

## Contracts worth checking

| Component | Properties |
| --- | --- |
| Any | `lifecycle.ts`; the DOM agrees with the emitted value; a disabled component emits nothing |
| Numeric or text field | Emitted values satisfy the documented limits; after blur the field shows the emitted value |
| Form control | `setDisabledState` blocks every way of changing the value; `reset` and `writeValue` reach the DOM |
| Search, select, autocomplete | The latest request wins; a failure clears the loading state; nothing is both loading and failed |
| List with selection | The selection is a subset of the items; counts equal the number of rows; removing an item removes it from the selection |
| Wizard, tabs, accordion | Exactly one panel is active; no step is reachable before its precondition holds |
| Overlay, menu, dialog | Escape closes it; focus returns to the trigger; at most one is open |

## Angular facts

- **Errors arrive as console errors.** Angular's `ErrorHandler` catches exceptions in handlers and templates and, with `provideBrowserGlobalErrorListeners()`, in timers and promises. In Angular 22 only `noConsoleErrors` saw them. In Angular 19 an exception in a timer came through `noUncaughtExceptions` instead. Export all three.
- **NG0100 is an extra check.** `provideCheckNoChangesConfig({ exhaustive: true, interval: 100 })` in the harness reports changed expressions in OnPush and zoneless components, which Angular does not check by default.
- **The first state is empty.** It was captured before Angular had rendered in every one of six runs. `scenarioState` is `null` then.
- **`window.ng` works in extractors** of development builds: `state.window.ng.getComponent(element)` returns the instance, and signals can be read from it. Useful where no harness exists. Prefer `expose`, because private fields are not a contract.
- **Generated ids change with every mount.** Material and the CDK count up (`mat-select-0`, `mat-select-2`, ...), and Bombadil matches a recorded click by test id first, then by id. Give controls a `data-testid` if shrinking stalls after remounts.
- **The leak check compares cycles.** Root services may register something on first use, so `lifecycle.ts` takes the state after the first unmount as its baseline and reports growth after that.

## Storybook

Fuzz every story of a static build. This needs the files in `bombadil/`, but no scenarios:

```sh
npx ng run <project>:build-storybook
node bombadil/run.mjs --storybook storybook-static
node bombadil/run.mjs --storybook storybook-static example-button--primary
```

For a story with its own contract, pass a specification by hand. Keep the address in quotes:

```sh
npx bombadil browser fuzz --headless --allow-url 'http://localhost:6006/iframe.html?id=example-button--primary*' \
  --time-limit-run 15s --output-path out/button.bin \
  'http://localhost:6006/iframe.html?id=example-button--primary&viewMode=story' button.ts
```

- `story.ts` also fails when a story does not exist or does not render, so that a typo in the id does not fuzz an error page.
- Leave `Reload` out. A story reloads dozens of modules, which cost four fifths of the actions in one test.
- MSW handlers do not answer unless you pass `--instrument-javascript ''`.

## CI

Runs are random, so a pull request can fail because of an older bug. Use a short run there, and a long one every night. This Azure Pipelines job has not been run yet:

```yaml
- script: npm ci
- script: npx tsc -p bombadil && npx ng build --configuration bombadil
- script: node bombadil/run.mjs --fuzz 1m          # exit code 2 fails the step
- publish: bombadil/out
  artifact: bombadil-traces
  condition: failed()
```

Hosted Ubuntu images include Chrome. Add `--no-sandbox` in a container. Traces can contain whatever was on the screen, so use made-up data in scenarios.
