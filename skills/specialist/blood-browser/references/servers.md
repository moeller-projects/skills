# Servers: Playwright, Puppeteer, Selenium and the HTTP API

Contents: [Which server](#which-server) · [Playwright and Puppeteer](#playwright-and-puppeteer) · [Selenium](#selenium) · [HTTP API](#http-api) · [Tokens](#tokens) · [What differs from Chrome](#what-differs-from-chrome)

None of this exists in the native Windows build. Use WSL there.

## Which server

| Command | Speaks | For |
|---|---|---|
| `serve --cdp` | Chrome DevTools Protocol | Playwright, Puppeteer |
| `serve --webdriver` | WebDriver and BiDi | Selenium |
| `serve` | REST, JSON in and out | An app or script that renders many pages |
| `serve --mcp` | MCP over HTTP | Agents on another machine, see `mcp.md` |

- They all default to `127.0.0.1:9222`, which is also Chrome's debugging port. Only one can have it, so choose a port. `--cdp` and `--webdriver` can share one process and port.
- `--port 0` picks a free port with `--cdp` and `--webdriver`, not with plain `serve`.
- Their options differ: `--workers` belongs to plain `serve`, `--allow-origin` to the others. An unknown option stops the start with exit 2.
- SIGTERM ends a server cleanly with exit 0.

## Playwright and Puppeteer

**A project with a Playwright suite.** One line in the config is enough. The tests stay as they are:

```js
// playwright.config.mjs
use: { launchOptions: process.env.BB_BIN ? { executablePath: process.env.BB_BIN } : {} }
```

```bash
BB_BIN="$(command -v blood-browser)" npx playwright test
```

**A script of your own.** Connect to a server, so that starting it costs nothing each time:

```bash
npm install playwright-core        # no browser download
CDP_URL=$(bash scripts/bb_cdp.sh start) node check.mjs
bash scripts/bb_cdp.sh stop
```

```js
// check.mjs
import { chromium } from 'playwright-core';

const browser = await chromium.connectOverCDP(process.env.CDP_URL);
try {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await context.newPage();
  await page.goto('http://localhost:5173/');
  await page.getByRole('button', { name: 'Add to cart' }).click();
  await page.locator('output').filter({ hasText: '1' }).waitFor({ timeout: 5000 });
  await page.screenshot({ path: 'cart.png', timeout: 5000 });
  await context.close();
} finally {
  await browser.close();
}
```

Puppeteer: `puppeteer.connect({ browserURL: process.env.CDP_URL })` and `browser.disconnect()` at the end, or `puppeteer.launch({ executablePath })`.

- Without a token, a CDP server opens private addresses **and local files**. For public sites start it in token mode. `--allow-origin https://shop.example` limits which hosts pages can contact, but leaves files open to the client.
- Each client gets its own contexts, and they vanish when it disconnects. Save a login with `context.storageState({ path })` and pass that file to the next `newContext`.
- A page may use 768 MiB. For `Page memory limit exceeded` start with `--page-memory-mb=1536`, and use a fresh page for each batch: removed DOM nodes are only freed with the page.
- `--disable-frame-rate-limit` shortens suites that wait for animation frames.
- `--block-request='*,POST,*'` refuses every POST. A safe way to explore a live site.
- `headerTemplate` and `footerTemplate` of `page.pdf()` are ignored. Use CSS margin boxes.

## Selenium

```python
from selenium import webdriver
from selenium.webdriver.chrome.service import Service

with webdriver.Chrome(service=Service("/usr/local/bin/blood-browser")) as driver:
    driver.get("http://localhost:5173/")
    print(driver.title)
```

The program takes the place of ChromeDriver; don't set a browser path. For a running server use `webdriver.Remote("http://127.0.0.1:4444", options=webdriver.ChromeOptions())` with `serve --webdriver --port 4444`. BiDi works with `options.enable_bidi = True`.

## HTTP API

```bash
blood-browser serve --port 9223 --workers 2
curl -fsS http://127.0.0.1:9223/v1/markdown -H 'Content-Type: application/json' \
  -d '{"url":"https://example.com","main_only":true,"json":true}'
```

- `POST /v1/` + `render`, `screenshot`, `markdown`, `html`, `text`, `links`, `metadata`, `tables`, `extract`, `evaluate`, `pdf`. The fields are the CLI flags with underscores: `wait_for`, `main_only`, `full_page`, `timeout_ms`. `actions` and `spec` are real JSON, not strings. A misspelt field is refused with a hint. `/openapi.json` has them all.
- Without `"json": true` you get the plain result, and failures of the page appear only in the `X-Blood-Note` header.
- **The HTTP status describes the job, not the site.** A site's 404 answers 200 here; its own status is in the envelope. 429 or 503: the queue is full, wait. 409: the session is busy. 422: no such element or a script error. 403: blocked by policy. 504: out of time, and time in the queue counts.
- `"session": "<random string>"` keeps cookies between jobs, for 15 minutes without use and until a restart. One request at a time for each session. Whoever knows the name can use the cookies, so make it long and random.
- Memory: plan `workers × memory-mb` (1024 by default) plus some reserve. If `--workers` is missing, there's one worker per CPU, up to 8, and up to three times as many during a rush.
- `/health` says that it runs, `/ready` that it has room, `/metrics` shows the queue, timeouts and kills.

For a permanent service under systemd, start from the project's hardened unit, `packaging/blood-browser.service`, and add `LoadCredential=token:/path/to/token` and `--token-file %d/token`. `serve --cdp` has no `--token-file`; give it `BLOOD_BROWSER_TOKEN` through an `EnvironmentFile`.

## Tokens

Set `BLOOD_BROWSER_TOKEN` for any mode, or `--token-file` for plain `serve`. Never `--token`, because other users can see it in the process list. Any address other than loopback requires one.

| Client | How to pass it |
|---|---|
| curl and other HTTP | `Authorization: Bearer TOKEN` on every request, `/health` included |
| Playwright | `connectOverCDP('http://127.0.0.1:PORT', { headers: { Authorization: 'Bearer ' + token } })` |
| Puppeteer | `connect({ browserURL: 'http://127.0.0.1:PORT', headers: { Authorization: 'Bearer ' + token } })` |
| A client that can't send headers | `ws://127.0.0.1:PORT/?token=TOKEN`. In an `http://` address the `?token=` gets lost and the answer is 401 |

A token also turns on the strict policy: no private addresses and no local files, and plain `serve` takes no `proxy` from a job. `--allow-private-networks` lifts the first and the last. The connection itself isn't encrypted, so reach a remote server through SSH or a VPN, never through an open port.

## What differs from Chrome

- According to the project's own runs (26 December 2026), 97 to 99.8 % of the Playwright tests that pass in Chrome pass here too, and 98 % of Puppeteer's over CDP. WPT, the web platform's own suite, stands at 71 %.
- Some CDP commands answer without doing anything. Check the effect, not the reply.
- Not there: audio and video, pausing in the debugger, WebRTC, prerendering, emulated vision deficiencies and sensors. Traces hold fewer events.
- If a test fails only here, run it once in real Chromium before you call it a bug in the app.
