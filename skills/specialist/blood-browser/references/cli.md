# Command line reference

Contents: [Commands](#commands) · [Addresses and input](#addresses-and-input) · [Output](#output) · [Exit codes](#exit-codes) · [Batches](#batches) · [Flags by purpose](#flags-by-purpose) · [PDF](#pdf) · [Repeatable output](#repeatable-output) · [Speed](#speed) · [Environment](#environment)

`blood-browser help` prints every flag of the page commands, which all share one list. `serve --help`, `serve --cdp --help`, `serve --webdriver --help`, `mcp --help`, `run --help` and `agent --help` cover the rest.

## Commands

| Command | Result | Envelope key |
|---|---|---|
| `markdown` | Formatted text with absolute links | `content` |
| `text` | Visible text, no final newline | `content` |
| `html` | The live DOM as markup, not the original bytes | `content` |
| `links` | `[{url, text, rel, internal}]`, first occurrence of each address | `data` |
| `metadata` | Title, description, canonical, Open Graph, feeds, JSON-LD, microdata | `data` |
| `tables` | A list of tables, each a list of rows of strings; `--format csv` | `data` |
| `extract --spec` | JSON in the shape of the spec | `data` |
| `eval --script` | The value of a JavaScript expression as JSON | `data` |
| `screenshot` | PNG, or JPEG for a `.jpg` name or `--format jpeg` | `base64` |
| `pdf` | PDF | `base64` |
| `render --outputs LIST` | Several of `screenshot,markdown,html,text,data` from one load | `data` |
| `run FILE.js` | What the script returns | |
| `agent --no-llm` | Browser tools as slash commands | |

Use `render` when you want two views of the same moment, such as `--outputs text,screenshot`. Two commands would load the page twice and may see different states.

## Addresses and input

- Without a scheme: `https://`, or `http://` for localhost.
- `--html '<p>...'` takes literal HTML. A URL beside it only sets the base address and isn't fetched. Scripts and resources in the HTML still run and load.
- `data:` and `file:///absolute/path` work in page commands. `run`, `agent`, MCP and the servers with a token refuse `file:`.
- `--script`, `--spec` and `--actions` read a file with `@name` and standard input with `@-` (one option only). Files must be UTF-8, not empty, at most 1 MiB. This is also the way around quoting trouble, and in Windows PowerShell 5.1 the only one.
- With `eval` and `extract`, a last bare argument after a URL counts as the script or spec. Use `--script` and `--spec`, or the last URL of a batch disappears.

## Output

- Without `-o`, the result goes to standard output. Warnings and errors go to standard error.
- `-o FILE` writes in one step, so there's never half a file. The directory must exist. New files are readable only by their owner (0600); `chmod` them if a web server or another user needs them.
- `--json` wraps the result: `url` (after redirects), `status`, `title`, `content_type`, `content` or `data` or `base64`, `notes`, `request_id`. With `-o`, the envelope goes into the file, so leave `--json` out when you want a real PNG or PDF.
- `status` is 0 for literal HTML.
- `notes` to take seriously: `page did not settle` (scripts were cut off), `returned with N requests pending` (something was still loading), failed stylesheets or scripts, a layout that was cut short.
- `--timings` adds microseconds per stage to the envelope.

## Exit codes

| Exit | Meaning | Codes in `error.code` |
|---|---|---|
| 0 | Something rendered. Not a promise that it's the right page | |
| 2 | Usage, bad JSON, bad address. Also every failure of `run` and `agent` | `bad_request`, `bad_url` |
| 3 | A file couldn't be read or written, or a port is taken | |
| 4 | Loading failed or a policy refused it | `dns_failed`, `connect_failed`, `tls_failed`, `proxy_failed`, `protocol_error`, `too_large`, `too_many_redirects`, `blocked`, `not_found` |
| 5 | Out of time | `timeout` |
| 6 | No such element, script error, unsupported content | `no_such_element`, `script_error`, `unsupported`, `internal` |

For several URLs the highest code wins. `blood-browser reference` prints this list as JSON.

## Batches

```bash
blood-browser markdown -j 4 --urls-file urls.txt --block-private-networks > pages.jsonl
blood-browser screenshot -j 2 -o 'shot-{n}.png' https://a.example https://b.example
```

- `--urls-file` takes one address per line, or `-` for standard input. Lines that start with `#` are skipped.
- `-j` allows 1 to 64 pages at once, 4 by default. Keep it at 1 or 2 against a single small site.
- Several URLs on standard output give JSON Lines in input order. The line of a failed page holds only `error` and `request_id`, its position in the list starting at 1, and **no address**. `bb_read.py` adds the address as `input`.
- With `-o`, put `{n}` in the name. A failed page writes no file and is named on standard error.
- Windows processes several URLs one after the other, whatever `-j` says.

## Flags by purpose

**Content**

| Flag | Effect |
|---|---|
| `--main-only` | Guesses the main block. Without a clear winner you get the whole page |
| `--selector CSS` | Only this element, the first match. Exit 6 if nothing matches |
| `--no-links`, `--no-images` | Shorter Markdown. The requests still happen |
| `--prefer-markdown` | Asks the site for `text/markdown` first; some docs sites have it |

**Waiting** (details in `interaction.md`): `--wait-until`, `--wait-for`, `--wait-function`, `--advance-ms`, `--delay-ms`, `--settle-ms` (5000), `--timeout` (30000, the whole job)

**Network**

| Flag | Effect |
|---|---|
| `--block-private-networks` | No private, loopback or link-local addresses, no local files. Checked at connection time, redirects included |
| `--allow-origin URL` | Only this exact origin, repeatable. Also no local files. Doesn't block private addresses by itself |
| `--block-hosts a.example,b.example` | Skip hosts and their subdomains |
| `--block image,font,style,script,media` | Skip resource types |
| `--proxy URL`, `--no-proxy LIST` | `http`, `https`, `socks5` (resolves here) or `socks5h` (resolves at the proxy). Proxy variables of the environment are ignored |
| `--insecure` | No certificate check. Only for your own test server |

**Identity**

| Flag | Effect |
|---|---|
| `-H 'Name: value'` | Sent to **every** host the page contacts, see `security.md` |
| `-b name=value` | Cookie for the page's host |
| `--cookie-jar FILE` | Reads and updates cookies between commands, one URL at a time |
| `--cookie-file FILE` | Read only: JSON, Netscape format or `name=value` lines |
| `--language de-DE` | The `Accept-Language` header, `en-US` by default. `navigator.language` stays `en-US` |

**Pictures**

| Flag | Effect |
|---|---|
| `--viewport 1280x720` | Also `--width` and `--height`. An `x`, not a comma |
| `--scale 2` | More pixels, same layout |
| `--full-page` | The whole page, with its lazy images. Doesn't scroll endless feeds |
| `--dark`, `--transparent` | Dark preference; no default background (PNG) |
| `--animations run\|finish\|freeze` | `finish` is the default |

## PDF

```bash
blood-browser pdf https://example.com/invoice --paper A4 --margin 15mm \
  --header-footer --print-background --page-ranges 1-3 -o invoice.pdf
```

`--header-footer` prints the title and page numbers; it needs margins. For your own header or footer, leave it out and use CSS margin boxes (`@page { @bottom-right { content: counter(page) } }`). `--tagged-pdf` adds a basic structure for headings, paragraphs and table cells.

Tools that call `chrome --headless --print-to-pdf=out.pdf URL` can call `blood-browser` with the same arguments.

## Repeatable output

`--clock-ms 1767225600000 --seed any-text --timezone UTC` fixes the date, `Math.random` and the time zone. Add `--viewport`, and install the same fonts wherever you compare pictures. The default time zone is UTC, or `TZ` if it's set.

## Speed

- `text`, `markdown`, `html` and `extract` don't load pictures anyway. `eval` and `screenshot` do, so `--block image` speeds up an `eval` on a page full of pictures.
- `--no-js` is many times faster when the server sends finished HTML. Compare once with and without it.
- `--wait-until load --wait-for '#list a'` ends earlier than the default wait on pages with chatty scripts.
- For hundreds of jobs start `serve` once instead of one process per page.

## Environment

| Variable | Use |
|---|---|
| `BLOOD_BROWSER_NO_UPDATE_NOTIFIER=1` | No update check. Set it on servers and in agents' shells |
| `BLOOD_BROWSER_TOKEN` | Bearer token for all server modes |
| `TZ` | Default time zone |
| `XDG_CACHE_HOME` | Where the font index is kept (`~/.cache/blood-browser`) |
| `BLOOD_JS_JIT=0` | Interpreter only, to rule out the compiler as the cause of a wrong result |
