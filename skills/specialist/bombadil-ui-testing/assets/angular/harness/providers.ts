import { provideBrowserGlobalErrorListeners, provideCheckNoChangesConfig } from '@angular/core';

/** What every scenario gets. Mirror the app: change detection mode, locale, translations, icons. */
export const sharedProviders = [
  provideBrowserGlobalErrorListeners(),
  // Reports NG0100 for OnPush and zoneless components too, as a console error.
  provideCheckNoChangesConfig({ exhaustive: true, interval: 100 }),
];
