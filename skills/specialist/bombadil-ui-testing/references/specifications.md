# Writing specifications

Supplements `npx bombadil skill show writing-specifications`. Facts below were checked against the 0.9.0 source and by running it.

Contents: [Skeleton](#skeleton) · [State](#what-an-extractor-can-read) · [Actions](#actions-and-generated-values) · [Reach](#what-the-default-actions-reach) · [Weights](#weights) · [Patterns](#property-patterns) · [Default properties](#default-properties) · [Type-checking](#type-checking) · [Terminal apps](#terminal-apps)

## Skeleton

```typescript
import { always } from "@antithesishq/bombadil";
import { actions, extract, weighted } from "@antithesishq/bombadil/browser";
import { clicks, inputs, scroll } from "@antithesishq/bombadil/browser/defaults/actions";
export {
  noConsoleErrors,
  noUncaughtExceptions,
  noUnhandledPromiseRejections,
} from "@antithesishq/bombadil/browser/defaults/properties";

export const explore = weighted([
  [40, clicks],
  [40, inputs],
  [10, scroll],
  [5, actions(() => ["Wait"])],
]);

const total = extract((state) => state.document.querySelector("#total")?.textContent ?? null);
export const totalIsNeverNegative = always(() => total.current === null || !total.current.startsWith("-"));
```

- Export only properties and action generators. Anything else, such as a constant, is an error. At least one generator is required.
- The module runs twice: in a small JavaScript engine that checks properties, and in the page, where extractors and custom actions run. Top-level code therefore must not touch `document` or `window`.
- An extractor may use only its `state` argument. Reading another cell's `.current` inside it is an error.
- Paths are relative to the working directory. Bombadil resolves its own modules from the binary, so `node_modules` only provides their types.

## What an extractor can read

`state.document` and `state.window` are the real page, including globals of the app. Also available: `errors.uncaughtExceptions`, `console` (warnings and errors since the previous action), `lastAction`, `navigationHistory`, `resources` (heap, DOM nodes, listeners) and `mediaQueries`.

`document.querySelector` stops at shadow roots and iframes. `queryAll(root, selector)` from `@antithesishq/bombadil/browser/dom` does not.

## Actions and generated values

```typescript
"Back" | "Forward" | "Reload" | "Wait"
{ Click: { fingerprint, point } }            // also DoubleClick and Hover; fingerprint: getFingerprint(element)
{ TypeText: { text: <string generator> } }
{ PressKey: { code: 13, shift, ctrl, alt, meta } }   // legacy key codes; an unknown code is silently skipped
{ Scroll: { origin: { x, y }, delta: { x, y } } }
{ MouseDrag: { from, to, steps: 5, delayMillis: 10 } }
{ SetViewport: { width: [320, 1280], height: 768 } }
{ SetFileInputFiles: { selector, files } }
```

Numbers may be `[min, max]` ranges. String generators:

| Generator | Produces |
| --- | --- |
| `{ Text: [1, 40] }` | Mostly ASCII with some Unicode, mostly short |
| `"Email"` | An address |
| `{ Regexp: "[a-z]{1,8}" }` | A match. Rust syntax. No `^`, `$` or `\b`: Bombadil panics. `\d` and `\w` include all of Unicode, so write `[0-9]` |
| `{ CharSet: CharSet.fromLiterals("a", "bc") }` | One entry, not a longer string. `CharSet.fromRange(from, to)` gives one character |

- `TypeText` inserts text like a paste: `beforeinput` and `input` fire, `keydown` and `keyup` do not. Use `PressKey` for handlers that listen to keys.
- Text is added at the cursor. Offer Ctrl+A (`{ PressKey: { code: 65, ctrl: true } }`), or values only ever grow.
- Dialogs are accepted automatically. Tabs that the page opens are closed.

Custom actions run in the page. Their arguments are fixed values, not generators, and a replay matches them exactly, so offer one action per value: `[1, 5, 99].map((n) => setMax(n))`. Keep randomness out of the handler.

```typescript
const setMax = registerCustomAction("setMax", async (_document, window, max: number) => {
  (window as any).app.setMax(max);
});
```

## What the default actions reach

Measured on test pages with one control of each kind, and checked against the source.

| Control | Default actions | With `interactions` from `controls.ts` |
| --- | --- | --- |
| Links, buttons, `role=button, link, checkbox, radio, switch, tab, menuitem, option, treeitem` | clicked | clicked |
| text, email, number (digits only), textarea | typed into | typed into; numbers also negative and decimal |
| search, password, tel, url | clicked, never typed into | typed into |
| date, time, month, week, color | clicked, value never changes | boundary values |
| range and other sliders | clicked in the centre only | arrow keys, Home, End |
| `<select>` | never | every option |
| `role=combobox` on a custom element, `gridcell`, `spinbutton`, `menuitemcheckbox` | never | clicked, arrow keys |
| `contenteditable`, `<summary>` | never | typed into, clicked |
| Fields inside an open shadow root | clicked, never typed into | typed into |
| Elements with only a click listener, file inputs | never | never: write a generator |

`interactions` leaves out `Reload`, `Back` and `Forward`, which reset a page under test. Add `navigation` from the defaults for a whole app.

## Weights

Every exported generator has the same weight, so a second export takes half of all actions from the first. Combine everything in one `weighted([...])` export. Weights are whole numbers. Generators that currently offer nothing do not count, so a high weight for a rare situation costs nothing elsewhere.

Write generators that depend on the state with `actions(() => ...)` and return `[]` when nothing applies, or use `.when(cell)`. Each replaces part of an existing generator: `clicks.filter((action) => ...)`. Export only the restricted version: `export *` from the defaults brings the original back.

## Property patterns

**Invariant over facts, not over time.** A deadline only triggers if nothing interrupts it for that long. In one comparison, a check of the form "settles within a second" missed a race in two of three two-minute campaigns. An immediate check found it within seconds.

```typescript
// Once nothing is pending, the list shows the answer to the latest request.
export const latestRequestWins = always(() => {
  const a = api.current;
  if (a === null || a.pending.length > 0) return true;
  return shown.current.every((text) => text === `Result for ${a.latest}`.trim());
});
```

**Transition.** Compare a state with the next one, and look at the action in between. `lastAction` comes from `@antithesishq/bombadil/browser/defaults/actions`.

```typescript
export const increaseAddsOne = always(() => {
  const before = count.current;
  return next(() => {
    const action = lastAction.current;
    const increased = action !== null && typeof action === "object" && "Click" in action
      && action.Click.fingerprint.accessibleName === "Increase";
    return !increased || before === null || count.current === before + 1;
  });
});
```

**Guarantee.** A thunk may return a formula, which keeps the precondition and its null checks in plain code.

```typescript
export const errorDisappears = always(() => {
  if (error.current === null) return true;
  return eventually(() => error.current === null).within(5, "seconds");
});
```

**Reached.** Do not write "this state must occur" as a property of a campaign. Some short run will miss it by chance, and `--exit-on-violation` then stops everything before a real bug is found. Count the state in the traces instead, see `SKILL.md`. A top-level `const` names its cell there.

**Leak.** `noResourceLeak` from `@antithesishq/bombadil/browser/extras/resources` compares a metric over a sliding window. Counts fall only when the browser collects garbage: a component without a leak climbed to about 440 listeners in a mount/unmount loop before dropping below 60. Set `growthLimit` well above that saw-tooth and use a window of a minute, or count exactly, as the Angular harness does.

Normalize both sides of a text comparison. `textContent` may be trimmed or collapsed while an input value is not, and generated text contains leading spaces and invisible characters.

## Default properties

| Property | Violated by |
| --- | --- |
| `noConsoleErrors` | Any `console.error`. In Angular this is where nearly all errors arrive |
| `noUncaughtExceptions` | Errors that reach the window |
| `noUnhandledPromiseRejections` | Rejections that reach the window |
| `noHttpErrorCodes` | Status 400 or above for the page itself, not for `fetch` or XHR |

Export the first three together. Which one reports an error depends on the framework and its version. An `always` property is reported again in every later state while it is false, so use `--exit-on-violation`.

## Type-checking

Use `"module": "preserve"`, `"moduleResolution": "bundler"`, `"allowImportingTsExtensions": true` and the `DOM` library. In 0.9.0 the npm package does not export `browser/dom` and `browser/extras/resources`, although both work at run time. `assets/angular/tsconfig.json` maps them with `paths`.

## Terminal apps

```sh
npx bombadil terminal fuzz --specification tui.ts --time-limit-fuzz 2m --time-limit-run 10s --output-path out/tui.bin -- my-tui --option
npx bombadil trace out/tui-0.bin --screen --state 40..50
```

- Options go before `--`. The specification is an option here, not a positional argument.
- Import from `@antithesishq/bombadil/terminal`. Read the screen with `state.grid.rowText(0)`, and also `state.cursor`, `state.scrollback` and `state.exitStatus`.
- Actions: `{ TypeText: <string generator> }`, `Resize`, `Click`, `ScrollUp`, `ScrollDown`, `{ Wait: {} }`. The text generator is the value itself, not nested under `text`.
- Ready-made key sets such as `CharSets.CONTROL_ARROWS` and the helper `typeFromSet` are in `@antithesishq/bombadil/terminal/defaults/actions`.
- There are no custom actions. Default properties: exit code 0, and no U+FFFD on the screen.
