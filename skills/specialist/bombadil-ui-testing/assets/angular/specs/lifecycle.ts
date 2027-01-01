import { always } from "@antithesishq/bombadil";
import { weighted } from "@antithesishq/bombadil/browser";
import { interactions } from "./lib/controls.ts";
import { harness, lifecycle, wait } from "./lib/harness.ts";
export {
  noConsoleErrors,
  noUncaughtExceptions,
  noUnhandledPromiseRejections,
} from "@antithesishq/bombadil/browser/defaults/properties";

export const explore = weighted([
  [85, interactions],
  [10, lifecycle],
  [5, wait],
]);

// Root services may register something once, on first use. After one full cycle nothing may be added.
export const leavesNothingBehind = always(() => {
  const first = harness.current;
  if (first === null || first.mounted || first.cycles !== 1) return true;
  const baseline = first.leftovers;
  return always(() => {
    const h = harness.current;
    if (h === null || h.mounted) return true;
    return (
      h.leftovers.listeners <= baseline.listeners &&
      h.leftovers.intervals <= baseline.intervals &&
      h.leftovers.overlays <= baseline.overlays
    );
  });
});
