# Waiting, forms, sessions and scripts

Contents: [Waiting in detail](#waiting-in-detail) · [Actions](#actions) · [Actions or script](#actions-or-script) · [Scripts](#scripts) · [HTTP status in scripts](#http-status-in-scripts) · [Cookies and logins](#cookies-and-logins) · [Secrets](#secrets) · [Tabs, dialogs, files](#tabs-dialogs-files) · [Try steps by hand](#try-steps-by-hand)

## Waiting in detail

Order inside a job: `--wait-until`, then `--wait-for`, `--wait-function`, `--delay-ms`, then the actions, then the output.

| `--wait-until` | Ends when |
|---|---|
| `settled` (default) | Loaded, and nothing that looks unfinished changes any more. A request that hangs stops counting after 2 seconds |
| `load` | The load event and what the output needs |
| `domcontentloaded` | HTML parsed, deferred scripts run. Pictures may be missing |
| `networkidle0`, `networkidle2` | At most 0 or 2 requests for 500 ms. Polling pages never get there |

- `--wait-for` is satisfied by a hidden element too.
- A condition that is never met fails: exit 6 for `--wait-for`, exit 5 for `--wait-function`.
- `page did not settle` in the notes means that scripts kept running past `--settle-ms`. The content may still be complete. Wait for something specific instead of raising the limit.

A useful condition for "the list is really there":

```bash
--wait-function 'document.querySelectorAll("#shelf li").length > 0 && !document.querySelector(".skeleton")'
```

## Actions

A JSON array for `--actions`, up to 1,000 steps:

| Step | Effect |
|---|---|
| `{"click": "#save"}` | Waits until the element can be clicked |
| `{"fill": "#city", "value": "Kyoto"}` | Replaces the text of a field. Not for dates, sliders or colours |
| `{"type": "#q", "text": "tea"}` | Types key by key and keeps what was there |
| `{"press": "Enter"}` | A key for the focused element, also `Control+a`, `ArrowDown` |
| `{"select": "#size", "value": "m"}` | By value, not by label |
| `{"check": "#agree"}` | Add `"checked": false` to clear it |
| `{"hover": ".menu"}` | Moves the pointer there |
| `{"scroll": {"y": 800}}` | Add `"selector"` inside for a scrolling box |
| `{"wait_for": "#done"}` | Until it exists |
| `{"wait_function": "window.ready"}` | Until the expression is true |
| `{"delay_ms": 200}` | Last resort |
| `{"evaluate": "..."}` | Runs JavaScript, the result is dropped |

A misspelt step stops the job before it starts: exit 2 and a list of the valid steps. To keep JSON readable and out of the process list, pass it with `--actions @steps.json` or `--actions @-`.

## Actions or script

| | `--actions` | `run`, `agent`, MCP |
|---|---|---|
| An element that isn't there yet | `click` waits for it | `click` fails at once. `wait` first |
| Several matches | Uses the first, silently | Refuses, and asks for a unique target |
| Find by role, name or text | No | Yes: `{role: 'button', name: 'Save'}` |
| Dates, ranges, colours | No | `fill` sets them |
| Password fields | Accepts plain text | Only with `--secret` |
| Private addresses | Allowed | Need `--allow-private-networks` |
| Exit code | 5 or 6 | 2 |

Use actions for one page and a fixed sequence, a script for everything else.

## Scripts

```bash
blood-browser run flow.js --allow-origin https://shop.example --trace > result.json 2> steps.jsonl
```

The file is the body of an async function with `page`. There's no Node, `fetch`, DOM, file system or environment. Return a string for plain text or an object for JSON; without `return` you get the last result.

- `page.goto(url)`: only `http` and `https`
- `page.wait('#x')`, `page.wait(300)`, `page.wait({text: 'Saved', timeoutMs: 5000})`
- `page.click`, `hover`, `check`, `press`, `select(selector, value)`, `fill(selector, value)`, `scroll({y: 600})`
- `page.extract(spec)`, `markdown()`, `html()`, `links()`, `structured_data()`, `tree()`, `elements()`, `forms()`, `find(...)`
- `page.evaluate(() => document.title)`: runs in the page and can't see variables of the script. Build a string if you need to pass one: ``page.evaluate(`document.querySelector(${JSON.stringify(sel)}).value`)``
- `page.screenshot('name.png')`: needs `--download-dir`. An existing name isn't replaced; you get `name (1).png`
- Every call takes `timeoutMs`, at most 60000

Targets are a selector, `{ref: 'e3'}`, `{role, name}` or `{text}`. Refs belong to one page and die on navigation, so use selectors or roles in files that you keep.

`--trace` writes one line per call to standard error, with `step`, `tool`, `ok` and `ms`, never arguments. `--tools goto,wait,extract` makes a script read-only: any other call fails. Read a script before you run it; it may click "Buy".

## HTTP status in scripts

`goto` says "Navigated" for a 404 as well. Check it like this after each `goto` that matters:

```js
const status = await page.evaluate(() => performance.getEntriesByType('navigation')[0].responseStatus);
if (status !== 200) throw new Error('Got HTTP ' + status);
```

## Cookies and logins

Every command starts with a clean browser. Three ways to keep a login:

| Way | Keeps | For |
|---|---|---|
| Everything in one `run` script | Cookies, storage, page state | Most flows |
| `--cookie-jar jar.json` on each command | Cookies only | A few separate commands |
| Playwright `storageState` over CDP | Cookies and local storage | Reuse across days, apps that keep tokens in local storage |

```bash
umask 077
blood-browser text "$SITE/sign-in" --cookie-jar jar.json --selector '#account' \
  --actions '[{"fill":"#name","value":"demo"},{"click":"button"},{"wait_for":"#account"}]' &&
blood-browser tables "$SITE/orders" --cookie-jar jar.json --format csv -o orders.csv
```

- Wait for something that only a signed-in page shows. "No error" isn't a login.
- One jar, one command at a time. Treat the file as a password: not in the repository, deleted afterwards.
- One-time codes, CAPTCHAs and passkeys need the user. Ask, don't try.
- Use test accounts. Don't sign in to someone's real account on your own initiative.

## Secrets

Scripts, `agent` and MCP refuse literal passwords. Grant a variable by name for one exact origin, and the value never appears in the script or the output:

```bash
# SHOP_PW is already in the environment. Ask the user to put it there; never write its value yourself.
blood-browser run login.js --allow-origin https://shop.example --secret SHOP_PW=https://shop.example
```

```js
await page.fill('#user', 'ada');
await page.fill({ selector: '#password', secret: 'SHOP_PW' });
await page.press('Enter');
```

Plain `http` is accepted only for loopback. Text that matches the secret is shown as `[redacted]`. From then on that browser refuses `screenshot` and `evaluate`, so end a login script with `markdown` or `extract`.

The page itself can read what you fill in. Grant a secret only to the site it belongs to.

## Tabs, dialogs, files

- **New tabs.** `--actions` stay on the first page. Take the `href` and open it, or in a script: `await page.click('#open'); await page.tabs({action: 'switch', tab: '@2'}); await page.wait('h1')`.
- **Dialogs.** `alert` is closed and `confirm` is answered with Cancel. If a flow needs OK, replace it before the click: `{"evaluate": "window.confirm = () => true"}`. That approves whatever is asked, so check with the user first.
- **Upload.** `await page.upload({selector: '#file', filename: 'notes.txt', data: '<base64>'})`. Never a path on the host.
- **Download.** `--download-dir DIR` for `run` and MCP, then click. Files are new, never replaced. A bare download address is easier with `curl`.

## Try steps by hand

```bash
blood-browser agent --no-llm --url https://example.com <<'END'
/elements
/click {"role":"link","name":"Learn more"}
/tree {"limit":2000}
/quit
END
```

It's the quickest way to find a selector that works. A failed step prints an error and the session goes on, and the exit code is still 0, so don't build automation on it. `/save flow.js` with `--download-dir .` turns the steps into a script for `run`.

`agent` without `--no-llm` starts a second AI with its own provider key and sends it the page text. You are the agent here, so leave that mode to the user.
