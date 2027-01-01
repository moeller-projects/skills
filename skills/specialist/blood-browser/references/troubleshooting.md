# Troubleshooting

First find out which side has the problem:

```bash
blood-browser doctor                                          # exit 0: fonts and certificates are there
blood-browser text --html '<p>ok</p>'                         # the program itself
blood-browser text URL --json --block-private-networks        # status, title, final address, notes
```

## The result is empty, incomplete or wrong

| What you see | Cause | What helps |
|---|---|---|
| "Loading...", a skeleton, an empty list | Read too early | `--wait-for` or `--wait-function` for the content itself |
| Only a cookie or consent dialog | The site waits for a choice | Click "Reject" in `--actions`, then `wait_for` the content |
| `Just a moment...`, "verify you are human" | Bot protection | Stop, tell the user, look for an API |
| Content is there, but the wrong page | A redirect, a login, a 404 | Compare `url`, `status` and `title` |
| `nothing matches main`, exit 6 | The selector is wrong | `agent --no-llm --url URL --task /tree` |
| Every field is `null` | Wrong selector, or read too early | Print one record with `html --selector`, then add a wait |
| Part of the page is missing | iframe or shadow DOM | `extraction.md`, "Shadow DOM and iframes" |
| `page did not settle` | Scripts never rest | Wait for something specific. The content may be complete |
| Different from Chrome | An engine gap | Try the same step in real Chromium. If that works, use it for this site |

## A step fails

| Message | Meaning |
|---|---|
| `gave up waiting for an actionable #x` | Not there, hidden, disabled or covered. Take a screenshot at the same viewport and look |
| `No match. Request tree again` | In `run`, `agent` and MCP, `click` doesn't wait. Put `wait` before it |
| `More than one match` | Use a unique selector, or role and name |
| `Node is no longer connected` | The page changed. New `tree`, new ref |
| `Expected a text field, not an input of type date` | `fill` in `--actions` is for text only. In `run` it sets dates too |
| `Never enter a literal password` | Use `--secret`, see `interaction.md` |
| `Unexpected identifier` with `await` | `eval` has no top-level `await`. Use `(async () => { ... })()` |
| `spec must be a JSON object` | The shell broke the quotes. Put the JSON in a file and pass `--spec @file` |

## It can't connect

| Message | Meaning |
|---|---|
| `127.0.0.1 is on a private network` | The policy works. For your own dev server leave out `--block-private-networks`, or add `--allow-private-networks` in `run`, `agent` and MCP |
| `net::ERR_BLOCKED_BY_CLIENT` | The same, over CDP or in scripts |
| `Origin outside the configured allowlist` | A redirect or a resource left `--allow-origin` |
| `dns_failed`, `connect_failed` | It reads `/etc/resolv.conf` and ignores proxy variables. Behind a proxy pass `--proxy` |
| `tls_failed` | Missing `ca-certificates`, an own CA that isn't in the system store, or a bad certificate |
| `port 1 is not for web pages` | Browsers refuse some ports. Move the server to another one |
| `Address already in use`, exit 3 | Often a real Chrome on 9222. Another port, or `bash scripts/bb_cdp.sh start` |
| `unknown option for serve --cdp: --workers` | An option of plain `serve` |
| 401 from Playwright or Puppeteer | Pass `headers: { Authorization: 'Bearer ' + token }`. `?token=` works only in a `ws://` address |
| 403 from MCP over HTTP | The request has an `Origin` header |

## It doesn't start

| What you see | Meaning |
|---|---|
| `Illegal instruction`, or the installer says "no AVX2" | The CPU, or the CPU type of the virtual machine, lacks AVX2. See `install.md` |
| `unexpected argument '--block-private-networks'` | Older than 0.1.13. Ask the user to update |
| `not available in the experimental Windows build` | Use WSL for servers, MCP, `run` and `agent` |
| Text shows as boxes in screenshots | Missing fonts: `fonts-noto-cjk`, `fonts-noto-color-emoji`, `fonts-noto-core` |

## Report a bug

Reduce it to one small HTML file and one command, with `blood-browser version`. Remove private data. Offer it to the user; opening an issue is their decision.
