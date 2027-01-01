/**
 * Counts what a destroyed component can leave behind: listeners on window, document, html and body,
 * running intervals, and open CDK overlays. Unlike Bombadil's `js_event_listeners` metric, the count
 * is exact and does not depend on garbage collection. Not counted: timeouts, observers, and
 * subscriptions to root services.
 *
 * `main.ts` imports this first, so that it sees every registration.
 */
export interface Leftovers {
  listeners: number;
  intervals: number;
  overlays: number;
}

interface Registration {
  target: EventTarget;
  type: string;
  callback: unknown;
  capture: boolean;
}

const longLived = new Set<EventTarget>([window, document, document.documentElement, document.body]);
const registrations = new Set<Registration>();
const intervals = new Set<unknown>();

const captureOf = (options?: boolean | EventListenerOptions) =>
  typeof options === 'boolean' ? options : !!options?.capture;

const find = (target: EventTarget, type: string, callback: unknown, capture: boolean) =>
  [...registrations].find(
    (r) => r.target === target && r.type === type && r.callback === callback && r.capture === capture,
  );

const { addEventListener, removeEventListener } = EventTarget.prototype;

EventTarget.prototype.addEventListener = function (type, callback, options) {
  addEventListener.call(this, type, callback, options);
  const target = this ?? window;
  const capture = captureOf(options);
  if (!callback || !longLived.has(target) || find(target, type, callback, capture)) return;
  const registration = { target, type, callback, capture };
  registrations.add(registration);
  if (typeof options !== 'object') return;
  const forget = () => registrations.delete(registration);
  if (options.once) addEventListener.call(target, type, forget, { once: true, capture });
  if (options.signal) addEventListener.call(options.signal, 'abort', forget, { once: true });
};

EventTarget.prototype.removeEventListener = function (type, callback, options) {
  removeEventListener.call(this, type, callback, options);
  const registration = find(this ?? window, type, callback, captureOf(options));
  if (registration) registrations.delete(registration);
};

const { setInterval, clearInterval, clearTimeout } = window;
window.setInterval = ((...args: Parameters<typeof setInterval>) => {
  const id = setInterval(...args);
  intervals.add(id);
  return id;
}) as typeof window.setInterval;
// Both functions clear both kinds of timer.
window.clearInterval = (id) => {
  intervals.delete(id);
  clearInterval(id);
};
window.clearTimeout = (id) => {
  intervals.delete(id);
  clearTimeout(id);
};

export function leftovers(): Leftovers {
  return {
    listeners: registrations.size,
    intervals: intervals.size,
    // An empty child is only a backdrop.
    overlays: document.querySelectorAll('.cdk-overlay-container > :not(:empty)').length,
  };
}
