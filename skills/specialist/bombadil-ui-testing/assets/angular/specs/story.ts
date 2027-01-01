import { always, eventually } from "@antithesishq/bombadil";
import { extract, weighted } from "@antithesishq/bombadil/browser";
import { interactions } from "./lib/controls.ts";
import { wait } from "./lib/harness.ts";
export {
  noConsoleErrors,
  noUncaughtExceptions,
  noUnhandledPromiseRejections,
} from "@antithesishq/bombadil/browser/defaults/properties";

export const explore = weighted([
  [95, interactions],
  [5, wait],
]);

const story = extract((state) => ({
  rendered: (state.document.querySelector("#storybook-root")?.childElementCount ?? 0) > 0,
  failed: /sb-show-(errordisplay|nopreview)/.test(state.document.body?.className ?? ""),
}));

// Without these two, a story that does not exist or does not render would pass.
export const storyRenders = eventually(() => story.current.rendered).within(10, "seconds");
export const storyNeverFails = always(() => !story.current.failed);
