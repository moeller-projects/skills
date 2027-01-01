# Getting data out of a page

Contents: [Find the easiest source](#find-the-easiest-source) · [Learn the structure](#learn-the-structure) · [The spec](#the-spec) · [Shadow DOM and iframes](#shadow-dom-and-iframes) · [eval](#eval) · [Tables](#tables) · [Many pages](#many-pages) · [Endless lists](#endless-lists)

## Find the easiest source

Try these in order. The first ones survive a redesign of the page.

1. **The page's own API.** See what it fetched, then ask for that with `curl`:

   ```bash
   blood-browser eval https://shop.example/ --block-private-networks --wait-for '#shelf li' \
     --script 'performance.getEntriesByType("resource").map(r => r.initiatorType + " " + r.name)'
   ```

   Look for `fetch` and `xmlhttprequest` entries. Use only endpoints that the public page itself uses without a login.

2. **Data inside the page.** `metadata` returns JSON-LD, Open Graph and microdata. For framework state:

   ```bash
   blood-browser eval URL --script 'JSON.parse(document.querySelector("#__NEXT_DATA__").textContent).props'
   ```

3. **`tables` and `links`**, if that's what you need.
4. **`extract`** with a spec.
5. **`eval`** for everything else.

## Learn the structure

```bash
blood-browser agent --no-llm --url URL --task '/tree {"limit":6000}'
blood-browser html URL --selector '#shelf li'
```

`/tree` shows roles, names, ids and link targets of the rendered page, frames and shadow roots included, in far fewer tokens than HTML. It has no size limit of its own in this mode, so set one. Then print the HTML of one record and write selectors against that. `agent` refuses private addresses unless you add `--allow-private-networks`.

## The spec

A key maps to a selector (text of the first match) or to an object:

```json
{
  "title": "h1",
  "items": {
    "selector": "li.item", "all": true,
    "fields": {
      "id":    {"attr": "data-id", "type": "number"},
      "name":  "a",
      "url":   {"selector": "a", "attr": "href", "absolute": true},
      "price": {"selector": ".price", "regex": "[^0-9.]+", "replace": "", "type": "number"},
      "unit":  {"selector": ".price", "regex": "per (.+)", "group": 1},
      "about": {"selector": ".text", "type": "markdown"}
    }
  }
}
```

| Key | Effect |
|---|---|
| `selector` | CSS, relative to the parent record. Leave it out, or use `:scope`, for the record itself |
| `all` | Every match, in document order. No match gives `[]` |
| `fields` | An object for each match |
| `attr` | An attribute instead of the text |
| `absolute` | Resolve the value as an address |
| `type` | `text` (default), `number`, `markdown`, `html` (inside), `outer_html` |
| `regex` | With `group`, a capture. With `replace`, all matches are replaced first |

- **`null` has many causes:** no match, a bad selector, a failed number, a value that isn't there. An element that matches but shows no text gives `""`.
- **Select the record, then its fields.** Two parallel lists of names and prices slip out of step as soon as one price is missing.
- Mind the number format. `[^0-9.]+` turns `1.299,00 €` into nonsense. For German prices take the text and convert it yourself.
- Limits: 24 levels and 100,000 visits. If records near the end turn `null`, split the page with `--selector`.
- `extract` reads the page once. Wait for the data first, with `--wait-for`.

## Shadow DOM and iframes

| | Open shadow root | iframe |
|---|---|---|
| `text`, `markdown` | Included | Left out; Markdown shows a link "Embedded content" |
| `html`, `extract` | Not reached | Not reached |
| `agent`, `run`, MCP | `/tree` shows it | `"frame": 1` on most tools, numbers from `/tree` |

```bash
# Inside a shadow root
blood-browser eval URL --script 'document.querySelector("my-card").shadowRoot.querySelector(".price").textContent'
# A frame of the same origin
blood-browser eval URL --script 'document.querySelector("iframe").contentDocument.body.innerText'
```

For a frame of another origin, take its `src` and open that address as a page of its own.

## eval

- The result of the last expression is returned as JSON. A promise is awaited.
- There's no top-level `await` and no `return`. Use `(async () => { ...; return value })()`.
- Return plain data. A DOM node or a `Map` comes back as `{}`, a function and `undefined` as `null`.
- A string arrives in quotes, because the output is JSON.
- Longer code goes into a file: `--script @collect.js`.

## Tables

```bash
blood-browser tables URL --format csv -o prices.csv
```

A row span repeats its value and a column span is padded with empty cells. Layout tables are skipped. The CSV isn't protected against spreadsheet formulas: check cells that begin with `=`, `+`, `-` or `@` before someone opens the file in Excel.

## Many pages

Collect the addresses first, then read them in one batch:

```bash
blood-browser links https://blog.example/archive --block-private-networks --json > links.json
# keep the links you want in urls.txt, one per line, then:
python3 scripts/bb_read.py --urls-file urls.txt -- --main-only -j 2 > pages.jsonl
```

Each line has `input`, `ok` and `reason`. Report how many failed and why, and don't quietly drop them. Before a crawl, look at `/robots.txt` and the terms of the site, stay at a low `-j`, and stop when you see 429 or 503.

For numbered pages (`?page=2`) generate the list. For a "next" link, loop in a script: read, find the link, `goto`, with a fixed upper limit.

## Endless lists

`--full-page` doesn't scroll feeds. Scroll in a script until the count stops growing, with a limit:

```js
await page.goto('https://feed.example/');
let last = 0;
for (let i = 0; i < 20; i++) {
  await page.scroll({ y: 5000 });
  await page.wait(300);
  const n = await page.evaluate(() => document.querySelectorAll('li').length);
  if (n === last) break;
  last = n;
}
return await page.extract({ rows: { selector: 'li', all: true } });
```
