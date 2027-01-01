import { leftovers } from './leftovers';
import type { ComponentRef } from '@angular/core';
import { createApplication } from '@angular/platform-browser';
import { scenarios } from '../scenarios';
import { sharedProviders } from './providers';
import type { Harness } from './scenario';

async function start(): Promise<void> {
  const name = new URLSearchParams(location.search).get('scenario') ?? '';
  const load = scenarios[name];
  if (!load) throw new Error(`Unknown scenario "${name}". Known: ${Object.keys(scenarios).join(', ')}`);

  const { scenario } = await load();
  const app = await createApplication({
    providers: [...sharedProviders, ...(scenario.providers ?? [])],
  });
  const outlet = document.querySelector('#host')!;

  let ref: ComponentRef<unknown> | undefined;
  const harness: Harness = {
    mounted: false,
    cycles: 0,
    exposed: null,
    leftovers,
    mount() {
      if (ref) return;
      const host = document.createElement('div');
      outlet.append(host);
      ref = app.bootstrap(scenario.component, host);
      harness.mounted = true;
    },
    unmount() {
      if (!ref) return;
      ref.destroy();
      ref = undefined;
      outlet.replaceChildren();
      harness.mounted = false;
      harness.cycles++;
    },
  };
  window.__harness = harness;
  harness.mount();
}

// Logged as an error, so that a broken scenario violates `noConsoleErrors` instead of testing an empty page.
start().catch((error) => console.error(error));
