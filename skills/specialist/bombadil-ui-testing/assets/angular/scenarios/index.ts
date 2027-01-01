import type { Scenario } from '../harness/scenario';

/** Opened as `/?scenario=<name>`. Name the file `<name>.scenario.ts`, which is how `run.mjs` finds it. */
export const scenarios: Record<string, () => Promise<{ scenario: Scenario }>> = {
  // 'quantity-stepper': () => import('./quantity-stepper.scenario'),
};
