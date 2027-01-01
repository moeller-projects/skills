#!/usr/bin/env python3
"""Read web pages with blood-browser and refuse to pass off a failed page as content.

blood-browser exits 0 for a 404, a bot check and a page that still says "Loading...",
because the page did render. This wrapper checks each result, so that exit 0 here
means usable content.

  bb_read.py URL                                Markdown on stdout, one status line on stderr
  bb_read.py --as text URL                      text, html, links, metadata, tables or extract
  bb_read.py URL -- --main-only --wait-for h1   everything after -- goes to blood-browser
  bb_read.py --as extract URL -- --spec @s.json
  bb_read.py --urls-file urls.txt > pages.jsonl several URLs: one JSON object per line,
                                                in input order, each with its "input" URL

Private and loopback addresses are refused unless you pass --allow-private (local dev servers).

Exit: 0 all usable; 2-6 as blood-browser (usage, I/O, load, timeout, render);
10 HTTP error status; 11 bot check; 12 empty, unmatched or still loading;
13 a login page instead of the page you asked for. The highest wins.
The checks are heuristics, so look at the title and the address on stderr too.
Needs Python 3.9+ and blood-browser on PATH (or BLOOD_BROWSER_BIN).
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

# The whole title, apart from the name of the site or service. "Access denied" isn't here:
# ordinary pages use it for missing permissions and for articles about them.
BOT_TITLE = re.compile(
    r"^\W*(just a moment|attention required|one more step|robot check|pardon our interruption"
    r"|are you (a |an )?(human|robot)|ddos-guard)\W*(\|.*)?$", re.I)
BOT_TEXT = re.compile(
    r"performing security verification|verify(ing)? (that )?you are (a )?human"
    r"|enable javascript and cookies to continue|unusual traffic from your"
    r"|complete the (captcha|security check)|checking your browser before"
    r"|errors\W{1,2}edgesuite\W{1,2}net|reference\W+[0-9a-f]+\W{1,2}[0-9a-f]{6,}\W{1,2}[0-9a-f]{6,}", re.I)
WAITING = re.compile(r"^\W*(loading|please wait|one moment( please)?)\W*$", re.I | re.M)
LOGIN_TITLE = re.compile(r"^\W*(sign[ -]?in|log[ -]?in|log[ -]?on|anmelden|anmeldung|einloggen)( to [^|]{1,40})?\W*([|·–—-].*)?$", re.I)
LOGIN_STEP = re.compile(r"^(sign|log)[-_]?(in|on)(\.\w+)?$", re.I)
LOGIN_HOST = re.compile(r"^(login|signin|sso|accounts)\.", re.I)
EXIT = {"http_status": 10, "bot_check": 11, "empty": 12, "still_loading": 12, "login_page": 13, "no_result": 6}
# The browser's own page errors, see `blood-browser reference`.
CODES = {"bad_request": 2, "bad_url": 2, "timeout": 5, "no_such_element": 6, "script_error": 6,
         "unsupported": 6, "internal": 6}


def blank(value):
    """True if an extraction holds nothing at all: null, "", [], {} or only such values."""
    if isinstance(value, dict):
        return all(blank(v) for v in value.values())
    if isinstance(value, list):
        return all(blank(v) for v in value)
    return value is None or value == ""


def visible(kind, text):
    """The text that a reader would see, roughly. Only html has markup to remove."""
    if kind != "html":
        return text
    return re.sub(r"<[^>]*>", "\n", re.sub(r"(?is)<(script|style|title)\b.*?</\1\s*>", "", text))


def is_login(url):
    """True if the address itself says that it's a login page."""
    parts = urlsplit(url if "://" in url else "https://" + url)
    return bool(LOGIN_HOST.match(parts.netloc) or any(LOGIN_STEP.match(x) for x in parts.path.split("/")))


def waits(text):
    """True if "Loading..." stands on a line of its own and little else but links is there."""
    rest = re.sub(r"!?\[[^\]]*\]\([^)]*\)", "", WAITING.sub("", text))
    return bool(WAITING.search(text)) and len(" ".join(rest.split())) < 200


def judge(kind, page, asked=""):
    """Why this result can't be used, or None. `asked` is the address that was requested."""
    if "error" in page:
        return page["error"].get("code", "internal")
    status, title = page.get("status") or 0, page.get("title") or ""
    text = page.get("content")
    if text is not None:
        text = visible(kind, text)
    short = text is not None and len(text) < 3000
    if (short or text is None) and BOT_TITLE.search(title) or short and BOT_TEXT.search(text):
        return "bot_check"
    if status >= 400:
        return "http_status"
    # A login page that was asked for is fine. One that took the place of something else isn't.
    if not is_login(asked) and (is_login(page.get("url") or "") and (short or text is None)
                                or short and LOGIN_TITLE.search(title)):
        return "login_page"
    if text is None:
        # Metadata always has its fields and a page may have no links or tables.
        return "empty" if kind == "extract" and blank(page.get("data")) else None
    if waits(text):
        return "still_loading"
    return None if text.strip() else "empty"


def main():
    argv, extra = sys.argv[1:], []
    if "--" in argv:
        cut = argv.index("--")
        argv, extra = argv[:cut], argv[cut + 1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--as", dest="kind", default="markdown",
                   choices=["markdown", "text", "html", "links", "metadata", "tables", "extract"])
    p.add_argument("--allow-private", action="store_true", help="permit localhost, private networks and file: URLs")
    p.add_argument("--urls-file", help="more URLs, one per line, - for standard input; # starts a comment")
    p.add_argument("--json", action="store_true", help="one JSON object per line, also for a single URL")
    p.add_argument("--force", action="store_true", help="print the content of unusable pages too")
    p.add_argument("urls", nargs="*")
    a = p.parse_args(argv)

    urls = list(a.urls)
    if a.urls_file:
        try:
            raw = sys.stdin.buffer.read() if a.urls_file == "-" else pathlib.Path(a.urls_file).read_bytes()
            lines = raw.decode("utf-8-sig").splitlines()
        except (OSError, UnicodeDecodeError) as e:
            print(f"bb_read: can't read the list of URLs: {e}", file=sys.stderr)
            sys.exit(3)
        urls += [u.strip() for u in lines if u.strip() and not u.strip().startswith("#")]
    if not urls:
        p.error("give at least one URL")
    if any(x == "-o" or x.startswith(("-o", "--output")) for x in extra):
        p.error("redirect stdout instead of passing --output")

    # Through a file, an address that starts with "-" can't turn into an option.
    fd, listing = tempfile.mkstemp(prefix="bb-urls-", suffix=".txt")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("\n".join(urls) + "\n")
        cmd = [os.environ.get("BLOOD_BROWSER_BIN", "blood-browser"), a.kind, "--json", "--urls-file", listing]
        if not a.allow_private and "--block-private-networks" not in extra:
            cmd.append("--block-private-networks")
        try:
            run = subprocess.run(cmd + extra, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except FileNotFoundError:
            sys.exit("blood-browser isn't on PATH: see references/install.md")
    finally:
        os.unlink(listing)

    lines = [x for x in run.stdout.decode("utf-8", "replace").split("\n") if x.strip()]
    if not lines:  # a usage error, before any page
        sys.stderr.write(run.stderr.decode("utf-8", "replace"))
        sys.exit(run.returncode or 6)

    many, worst = a.json or len(urls) > 1, 0
    for i, url in enumerate(urls):
        # Answers come in input order. A failed page's line doesn't name its URL, so pair them here.
        page = json.loads(lines[i]) if i < len(lines) else {"error": {"code": "no_result", "message": "no answer"}}
        why = judge(a.kind, page, url)
        if why:
            worst = max(worst, EXIT.get(why) or CODES.get(why, 4))
        status, final = page.get("status", "-"), page.get("url", url)
        detail = page["error"].get("message", "") if "error" in page else page.get("title", "")
        moved = f" (from {url})" if final.rstrip("/") != url.rstrip("/") and "://" in url else ""
        print(f"{why or 'ok'} {status} {final}{moved} {detail!r}", file=sys.stderr)
        for note in page.get("notes", [])[:3]:
            print(f"  note: {note}", file=sys.stderr)
        if many:
            page.pop("request_id", None)
            print(json.dumps({"input": url, "ok": not why, "reason": why, **page}, ensure_ascii=False))
        elif not why or a.force:
            body = page["content"] if "content" in page else json.dumps(page.get("data"), ensure_ascii=False)
            sys.stdout.write(body if body.endswith("\n") else body + "\n")
    sys.exit(worst)


if __name__ == "__main__":
    main()
