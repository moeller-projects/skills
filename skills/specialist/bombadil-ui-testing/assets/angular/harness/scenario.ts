import { DestroyRef, EnvironmentProviders, Provider, Type, inject } from '@angular/core';
import type { Leftovers } from './leftovers';

/** One component in one setup. `component` is a small host that renders the component under test. */
export interface Scenario {
  component: Type<unknown>;
  providers?: (Provider | EnvironmentProviders)[];
}

/** What a scenario shares with the specification. `state()` must return JSON. */
export interface Exposed {
  state: () => unknown;
  actions?: Record<string, (...args: never[]) => void>;
}

/** `window.__harness`, read by extractors and called by custom actions. */
export interface Harness {
  mounted: boolean;
  /** Completed mount/unmount cycles. */
  cycles: number;
  mount: () => void;
  unmount: () => void;
  leftovers: () => Leftovers;
  exposed: Exposed | null;
}

// The name must not match any element id: `<div id="x">` also creates `window.x`.
declare global {
  interface Window {
    __harness?: Harness;
  }
}

/** Call in the constructor of a scenario component. */
export function expose(exposed: Exposed): void {
  const harness = window.__harness!;
  harness.exposed = exposed;
  inject(DestroyRef).onDestroy(() => (harness.exposed = null));
}
