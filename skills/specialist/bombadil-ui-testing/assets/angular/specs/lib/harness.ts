import { type JSON } from "@antithesishq/bombadil";
import { actions, extract, registerCustomAction } from "@antithesishq/bombadil/browser";

type HarnessSnapshot = {
  mounted: boolean;
  cycles: number;
  leftovers: { listeners: number; intervals: number; overlays: number };
  state: JSON;
};

/** `null` until Angular has bootstrapped. The first state of a run is usually that early. */
export const harness = extract<HarnessSnapshot | null>((state) => {
  const h = (state.window as any).__harness;
  if (!h) return null;
  return {
    mounted: h.mounted,
    cycles: h.cycles,
    leftovers: h.leftovers(),
    state: h.exposed?.state() ?? null,
  };
});

/** What the scenario passed to `expose`, or `null` while nothing is mounted. */
export function scenarioState<T extends JSON>() {
  return harness.map((h) => (h?.state ?? null) as T | null);
}

/** Calls an action that the scenario exposed, for example `call("respond", 0)`. */
export const call = registerCustomAction(
  "call",
  async (_document, window, name: string, ...args: JSON[]) => {
    (window as any).__harness.exposed.actions[name](...args);
  },
);

const mount = registerCustomAction("mount", async (_document, window) => {
  (window as any).__harness.mount();
});
const unmount = registerCustomAction("unmount", async (_document, window) => {
  (window as any).__harness.unmount();
});

/** Unmounts the component, and mounts it again. */
export const lifecycle = actions(() => {
  if (!harness.current) return [];
  return [harness.current.mounted ? unmount() : mount()];
});

/** Always available. Without it, a state that offers no other action ends the run with an error. */
export const wait = actions(() => ["Wait"]);
