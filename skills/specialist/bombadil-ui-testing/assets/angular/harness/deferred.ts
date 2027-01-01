import { Observable, Subscriber } from 'rxjs';

/**
 * A queue of unanswered requests for a fake service. Nothing is answered by a timer: a custom action
 * answers request `index`, so the order of responses is part of the recorded run and can be replayed.
 */
export class Deferred<Request, Response> {
  private readonly queue: { request: Request; subscriber: Subscriber<Response> }[] = [];
  /** The most recent request, answered or not. */
  latest: Request | null = null;

  add(request: Request): Observable<Response> {
    return new Observable((subscriber) => {
      const entry = { request, subscriber };
      this.latest = request;
      this.queue.push(entry);
      return () => {
        const index = this.queue.indexOf(entry);
        if (index !== -1) this.queue.splice(index, 1);
      };
    });
  }

  /** Unanswered requests, oldest first. Cancelled requests are gone. */
  pending(): Request[] {
    return this.queue.map(({ request }) => request);
  }

  respond(index: number, answer: (request: Request) => Response): void {
    const [{ request, subscriber }] = this.queue.splice(index, 1);
    subscriber.next(answer(request));
    subscriber.complete();
  }

  fail(index: number, error: unknown = new Error('The harness made this request fail')): void {
    const [{ subscriber }] = this.queue.splice(index, 1);
    subscriber.error(error);
  }
}
