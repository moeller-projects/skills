import type { ActionTemplate, Fingerprint } from "@antithesishq/bombadil/browser";
import type { StringGenerator } from "@antithesishq/bombadil/actions";
import {
  actions,
  extract,
  getFingerprint,
  registerCustomAction,
  weighted,
} from "@antithesishq/bombadil/browser";
import { ClickablePoints, isVisible, queryAll, Viewport } from "@antithesishq/bombadil/browser/dom";
import { clicks, hovers, scroll } from "@antithesishq/bombadil/browser/defaults/actions";

const press = (code: number, modifiers: { shift?: boolean; ctrl?: boolean } = {}): ActionTemplate => ({
  PressKey: { code, ...modifiers },
});

// --- Clicks -------------------------------------------------------------------------------------

// Widgets that the default `clicks` leaves out. `mat-select` is a `role=combobox` on a custom element.
const WIDGETS = [
  "[role=combobox]:not(input):not(textarea)",
  "[role=gridcell]",
  "[role=menuitemcheckbox]",
  "[role=menuitemradio]",
  "[role=slider]",
  "[role=spinbutton]:not(input)",
  "[contenteditable=true]",
  "summary",
]
  .map((selector) => `${selector}:not([aria-disabled=true])`)
  .join(",");

const widgets = extract((state) => {
  if (!state.document.body) return [];
  const points = new ClickablePoints(new Viewport(state.window));
  const targets: { fingerprint: Fingerprint; point: { x: number; y: number } }[] = [];
  for (const element of queryAll(state.document.body, WIDGETS)) {
    const point = isVisible(state.window, element) ? points.get(element) : null;
    if (point) targets.push({ fingerprint: getFingerprint(element), point });
  }
  return targets;
});

/** Clicks the widgets that the default `clicks` leaves out. */
export const widgetClicks = actions(() => widgets.current.map((target) => ({ Click: target })));

// --- Keyboard -----------------------------------------------------------------------------------

const focus = extract((state) => {
  let element = state.document.activeElement;
  while (element?.shadowRoot?.activeElement) element = element.shadowRoot.activeElement;
  if (!element || element === state.document.body) return null;
  return {
    kind:
      element instanceof HTMLInputElement
        ? element.type
        : (element as HTMLElement).isContentEditable
          ? "contenteditable"
          : element.localName,
    role: element.getAttribute("role") ?? "",
  };
});

const TEXT: Record<string, StringGenerator> = {
  text: { Text: [1, 40] },
  search: { Text: [1, 20] },
  password: { Text: [1, 20] },
  textarea: { Text: [1, 100] },
  contenteditable: { Text: [1, 40] },
  email: "Email",
  number: { Regexp: "-?[0-9]{1,5}([.][0-9]{1,2})?" },
  tel: { Regexp: "[+]?[0-9 ()/-]{1,16}" },
  url: { Regexp: "https?://[a-z0-9-]{1,12}[.][a-z]{2,3}(/[a-z0-9]{0,8})?" },
};

/** Types into every kind of text field, also inside shadow roots. Replaces the default `inputs`. */
export const typing = actions(() => {
  const text = TEXT[focus.current?.kind ?? ""];
  if (!text) return [];
  return weighted([
    [6, { TypeText: { text } }],
    [2, press(65, { ctrl: true })], // Ctrl+A, so that the next text replaces the field
    [1, press(8)], // Backspace
    [1, press(46)], // Delete
    [1, press(13)], // Enter
    [1, press(27)], // Escape
  ]).generate();
});

const ARROW_KEY_ROLES = ["combobox", "gridcell", "listbox", "menu", "menuitem", "option", "radio", "slider", "spinbutton", "tab", "treeitem"];

/** Operates the focused select, slider, radio, listbox or menu. */
export const widgetKeys = actions(() => {
  const at = focus.current;
  if (!at || !(["range", "radio"].includes(at.kind) || ARROW_KEY_ROLES.includes(at.role))) return [];
  // Left, up, right, down, home, end, page up, page down, enter, space, escape
  return [37, 38, 39, 40, 36, 35, 33, 34, 13, 32, 27].map((code) => press(code));
});

/** Moves the focus forwards and backwards. */
export const tabbing = actions(() => [press(9), press(9, { shift: true })]);

// --- Native pickers -------------------------------------------------------------------------------

const PICKERS = "select,input[type=date],input[type=time],input[type=datetime-local],input[type=month],input[type=week],input[type=color]";

// Known boundary values: a cleared field, a leap day, and the ends of a day, month and year.
const PICKER_VALUES: Record<string, string[]> = {
  date: ["", "2024-02-29", "1999-12-31", "2000-01-01"],
  time: ["", "00:00", "23:59"],
  "datetime-local": ["", "2024-02-29T00:00", "1999-12-31T23:59"],
  month: ["", "2024-02", "1999-12"],
  week: ["", "2020-W53", "2021-W01"],
  color: ["#000000", "#ffffff"],
};

const pickerChoices = extract((state) => {
  if (!state.document.body) return [];
  const points = new ClickablePoints(new Viewport(state.window));
  return queryAll(state.document.body, PICKERS).flatMap((element, index) => {
    // Only text-like inputs can be read-only: the attribute has no effect on selects and colours.
    if (element.matches(":disabled, input[readonly]:not([type=color])") || !points.get(element)) return [];
    const values =
      element instanceof HTMLSelectElement
        ? [...element.options].filter((option) => !option.matches(":disabled")).map((option) => option.value)
        : (PICKER_VALUES[(element as HTMLInputElement).type] ?? []);
    return values.map((value) => ({ index, value }));
  });
});

const pick = registerCustomAction("pick", async (document, _window, index: number, value: string) => {
  const element = queryAll(document.body, PICKERS)[index] as HTMLInputElement | HTMLSelectElement;
  element.focus();
  // React shadows `value` on the element and ignores the event if its own setter saw the change, so use the native one.
  Object.getOwnPropertyDescriptor(Object.getPrototypeOf(element), "value")!.set!.call(element, value);
  element.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
  element.dispatchEvent(new Event("change", { bubbles: true }));
});

/** Chooses in native selects and date fields, whose popups the browser draws outside the page. */
export const picking = actions(() => pickerChoices.current.map(({ index, value }) => pick(index, value)));

// --- Together -------------------------------------------------------------------------------------

/** Everything a user can do inside a component. Reload and history navigation are left out on purpose. */
export const interactions = weighted([
  [40, clicks],
  [20, widgetClicks],
  [40, typing],
  [30, widgetKeys],
  [10, picking],
  [5, tabbing],
  [5, hovers],
  [5, scroll],
]);
