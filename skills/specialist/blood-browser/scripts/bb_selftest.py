#!/usr/bin/env python3
"""Check that the installed blood-browser still behaves the way this skill says it does.

Run it after installing or updating. It serves its own pages on loopback, needs no internet
and takes a few seconds. A line that starts with CHANGED names a statement in the skill that
no longer holds for your version: trust the browser, not the skill, and correct the text.

  bb_selftest.py [--only WORD]        exit 0 if everything holds, 1 if something changed

Needs Python 3.9+ and blood-browser on PATH (or BLOOD_BROWSER_BIN).
"""
import http.server
import json
import os
import pathlib
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

BIN = os.environ.get("BLOOD_BROWSER_BIN", "blood-browser")
ENV = {**os.environ, "BLOOD_BROWSER_NO_UPDATE_NOTIFIER": "1"}
ENV.pop("BLOOD_BROWSER_TOKEN", None)
SEEN = []  # (port, path, headers) of every request the pages caused
LATE = "<div id=app>Loading...</div><script>setTimeout(()=>{app.innerHTML='%s'},%d)</script>"
PAGES = {
    "/plain": "<title>Plain</title><h1>Plain</h1><p>Text</p>",
    "/late": "<title>Late</title>" + LATE % ("Real content", 3500),
    "/button": "<title>Button</title>" + LATE % ("<button id=b onclick=this.textContent=1>go</button>", 600),
    "/frames": "<p>outer</p><iframe src=/plain></iframe><div id=h></div><script>"
               "h.attachShadow({mode:'open'}).innerHTML='<p class=s>shadow</p>'</script>",
    "/two": "<div class=c onclick=document.title=1>one</div><div class=c onclick=document.title=2>two</div>",
    "/links": "<title>Links</title><a id=a target=_blank href=/plain>popup</a>"
              "<button id=c onclick=\"document.title=confirm('?')?'yes':'no'\">ask</button>",
    "/login": "<input id=u><input id=p type=password>",
    "/third": "<p>x</p><script src=http://localhost:%d/s.js></script>",
}


class Site(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_GET(self):
        SEEN.append((self.server.server_port, self.path, {k.lower(): v for k, v in self.headers.items()}))
        code, kind, extra = 200, "text/html; charset=utf-8", []
        if self.path in PAGES:
            body = "<!doctype html>" + PAGES[self.path]
        elif self.path == "/moved":
            code, body, extra = 302, "", [("Location", "/plain")]
        elif self.path == "/pdf":
            kind, body = "application/pdf", "%PDF-1.4"
        elif self.path == "/s.js":
            kind, body = "text/javascript", ""
        else:
            code, body = 404, "<title>Nope</title>Unknown page"
        data = body.encode()
        self.send_response(code)
        for k, v in [("Content-Type", kind), ("Content-Length", str(len(data))), *extra]:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)


def serve():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_port


PORT, OTHER = serve(), serve()
PAGES["/third"] %= OTHER
URL = f"http://127.0.0.1:{PORT}"
TMP = tempfile.TemporaryDirectory(prefix="bb-selftest-")
DIR = pathlib.Path(TMP.name)


def bb(*args, stdin=None, env=None):
    r = subprocess.run([BIN, *map(str, args)], input=stdin, capture_output=True, text=True, encoding="utf-8",
                       timeout=60, env={**ENV, **(env or {})})
    return r.returncode, r.stdout, r.stderr


def page(*args, **kw):
    return json.loads(bb(*args, "--json", **kw)[1])


def script(text, *args, **kw):
    path = DIR / "script.js"
    path.write_text(text)
    return bb("run", path, *args, **kw)


def requests(port):
    return [(path, headers) for p, path, headers in SEEN if p == port]


class Server:
    """A blood-browser server on a free port, stopped at the end of the block."""

    def __init__(self, *args, token=""):
        self.args, self.token = args, token

    def __enter__(self):
        env = {**ENV, **({"BLOOD_BROWSER_TOKEN": self.token} if self.token else {})}
        self.log = open(DIR / "server.log", "w+")
        self.process = subprocess.Popen([BIN, "serve", *self.args], stdout=self.log, stderr=self.log, env=env)
        for _ in range(100):
            self.log.seek(0)
            found = re.search(r'127\.0\.0\.1:(\d+)|"port":(\d+)', self.log.read())
            if found:
                self.url = f"http://127.0.0.1:{found[1] or found[2]}"
                return self
            time.sleep(0.05)
        raise RuntimeError("server did not start")

    def __exit__(self, *exc):
        self.process.send_signal(signal.SIGTERM)
        self.code = self.process.wait(20)
        self.log.close()

    def ask(self, path, body=None, token=""):
        head = {"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})}
        call = urllib.request.Request(self.url + path, json.dumps(body).encode() if body else None, head)
        try:
            with urllib.request.urlopen(call, timeout=20) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()


# Each check is (name, statement in the skill, function that returns [expected, actual] pairs).
def rendering():
    yield "runs-scripts", "Page JavaScript runs before the output is made", lambda: [
        ("Final", bb("text", "--html", "<p>Draft</p><script>document.querySelector('p').textContent='Final'</script>")[1])]
    yield "404-exits-0", "An HTTP error page exits 0; only `status` shows it", lambda: [
        (0, bb("text", URL + "/nope")[0]), (404, page("text", URL + "/nope")["status"])]
    yield "late-content", "Content that comes seconds after load is missed without any note", lambda: [
        (["Loading...", []], [page("text", URL + "/late")[k] for k in ("content", "notes")])]
    yield "advance-ms", "--advance-ms runs page timers without waiting in real time", lambda: [
        ("Real content", bb("text", URL + "/late", "--advance-ms", 4000)[1])]
    yield "wait-function", "--wait-function waits for the content itself", lambda: [
        ("Real content", bb("text", URL + "/late", "--wait-function", "app.textContent!=='Loading...'")[1])]
    yield "final-url", "`url` in the envelope is the address after redirects", lambda: [
        (URL + "/plain", page("text", URL + "/moved")["url"])]
    yield "frames", "text leaves iframe content out and includes open shadow roots", lambda: [
        ((True, False), tuple(w in page("text", URL + "/frames")["content"] for w in ("shadow", "Plain")))]
    yield "extract-shadow", "extract selectors don't reach into shadow roots", lambda: [
        ({"s": None}, page("extract", URL + "/frames", "--spec", '{"s":".s"}')["data"])]
    yield "selector-first", "--selector uses the first match only", lambda: [
        ("one", bb("text", URL + "/two", "--selector", ".c")[1].strip())]
    yield "no-pdf-input", "PDF addresses fail with `unsupported`, exit 6", lambda: [
        ((6, "unsupported"), (bb("text", URL + "/pdf")[0], page("text", URL + "/pdf")["error"]["code"]))]
    yield "batch", "A batch answers in input order; a failed line has no URL; the highest exit code wins", batch
    yield "files", "screenshot writes PNG, pdf writes PDF", files
    if os.name == "posix":
        yield "file-mode", "-o creates files that only their owner can read (0600)", lambda: [
            (0, bb("text", URL + "/plain", "-o", DIR / "mode.txt")[0]), ("0o600", oct((DIR / "mode.txt").stat().st_mode & 0o777))]


def batch():
    code, out, _ = bb("text", URL + "/plain", URL + "/pdf", URL + "/two")
    rows = [json.loads(x) for x in out.splitlines()]
    return [(6, code), (["Plain", None, ""], [r.get("title") for r in rows]), (False, "url" in rows[1])]


def files():
    bb("screenshot", URL + "/plain", "-o", DIR / "a.png")
    bb("pdf", URL + "/plain", "-o", DIR / "a.pdf")
    return [(b"\x89PNG", (DIR / "a.png").read_bytes()[:4]), (b"%PDF", (DIR / "a.pdf").read_bytes()[:4])]


def interaction():
    def act(path, actions, js):
        code, out, _ = bb("eval", URL + path, "--actions", json.dumps(actions), "--script", js)
        return json.loads(out) if code == 0 else code

    yield "actions-wait", "A click in --actions waits for its element", lambda: [("1", act("/button", [{"click": "#b"}], "b.textContent"))]
    yield "actions-first", "A click in --actions takes the first of several matches", lambda: [("1", act("/two", [{"click": ".c"}], "document.title"))]
    yield "no-popups", "Page commands stay on the page when a link opens a new tab", lambda: [("Links", act("/links", [{"click": "#a"}], "document.title"))]
    yield "dialogs", "confirm() is answered with Cancel", lambda: [("no", act("/links", [{"click": "#c"}], "document.title"))]
    yield "wait-order", "A top-level --wait-for runs before the actions", lambda: [
        (6, bb("text", URL + "/plain", "--wait-for", "#new", "--timeout", 900, "--actions",
               '[{"evaluate":"document.body.id=\\"new\\""}]')[0])]
    yield "eval-await", "eval takes no top-level await; a returned promise is awaited", lambda: [
        (6, bb("eval", URL + "/plain", "--script", "await 1")[0]),
        ("3", bb("eval", URL + "/plain", "--script", "(async()=>await 3)()")[1])]


def policy():
    local = DIR / "local.html"
    local.write_text("<p>Local file</p>")
    probe = f"<script src={URL}/s.js></script><p>x"

    # Both return the exit code too: a refused option would also cause no requests.
    def reached(*flags):
        SEEN.clear()
        return bb("text", "https://example.org/", "--html", probe, *flags)[0], len(requests(PORT)) > 0

    def leaked(*flags):
        SEEN.clear()
        code = bb("text", URL + "/third", "-H", "Authorization: Bearer t", "-b", "sid=1", *flags)[0]
        return code, [("authorization" in h, "cookie" in h) for _, h in requests(OTHER)]

    yield "private", "Page commands reach private addresses unless --block-private-networks is set", lambda: [
        (0, bb("text", URL + "/plain")[0]), (4, bb("text", URL + "/plain", "--block-private-networks")[0])]
    yield "local-files", "Page commands read file: URLs unless --block-private-networks is set", lambda: [
        ("Local file", bb("text", local.as_uri())[1]), (4, bb("text", local.as_uri(), "--block-private-networks")[0])]
    yield "page-to-private", "A public page's scripts can call private hosts unless that flag is set", lambda: [
        ((0, True), reached()), ((0, False), reached("--block-private-networks"))]
    yield "header-leak", "-H goes to every host the page contacts; -b cookies stay with their host", lambda: [((0, [(True, False)]), leaked())]
    yield "allow-origin", "--allow-origin keeps requests, and so -H, on that origin", lambda: [((0, []), leaked("--allow-origin", URL))]


def tools():
    lan = "--allow-private-networks"
    yield "tools-private", "run, agent and mcp refuse private addresses by default", lambda: [(2, script(f"await page.goto('{URL}/plain')")[0])]
    yield "run-click", "click in run fails at once if the element isn't there; page.wait first", lambda: [
        (2, script(f"await page.goto('{URL}/button'); await page.click('#b')", lan)[0]),
        ("1", script(f"await page.goto('{URL}/button'); await page.wait('#b'); await page.click('#b');"
                     "return await page.evaluate(()=>b.textContent)", lan)[1].strip())]
    yield "run-ambiguous", "Tools refuse a selector with several matches", lambda: [(2, script(f"await page.goto('{URL}/two'); await page.click('.c')", lan)[0])]
    yield "passwords", "Tools refuse a literal password and take a granted secret", lambda: [
        (2, script(f"await page.goto('{URL}/login'); await page.fill('#p','x')", lan)[0]),
        (0, script(f"await page.goto('{URL}/login'); await page.fill({{selector:'#p',secret:'PW'}})", lan,
                   "--secret", f"PW={URL}", env={"PW": "s3cret"})[0])]
    yield "agent-exit", "A piped agent session exits 0 even if a step failed", lambda: [
        (0, bb("agent", "--no-llm", lan, "--url", URL + "/plain", stdin="/click #nope\n/quit\n")[0])]
    yield "tree", "agent --task /tree prints frames, roles and refs", lambda: [
        (True, 'heading "Plain"' in bb("agent", "--no-llm", lan, "--url", URL + "/frames", "--task", "/tree")[1])]
    yield "mcp", "MCP offers 24 tools and refuses private addresses by default", mcp


def mcp():
    calls = [("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}),
             ("tools/list", {}), ("tools/call", {"name": "goto", "arguments": {"url": URL + "/plain"}})]
    p = subprocess.Popen([BIN, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=ENV)
    answers = []
    for n, (method, params) in enumerate(calls):
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params}) + "\n")
        p.stdin.flush()
        answers.append(json.loads(p.stdout.readline())["result"])
        if n == 0:
            p.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
    p.stdin.close()
    p.wait(20)
    return [(24, len(answers[1]["tools"])), (True, answers[2].get("isError", False))]


def servers():
    def http(token=""):
        with Server("--port", str(free_port()), "--workers", "1", token=token) as s:
            return s.ask("/health")[0], s.ask("/v1/text", {"url": URL + "/plain"}, token)[0], s.ask("/v1/text", {"url": "file:///etc/hosts"}, token)[0]

    def cdp(token=""):
        with Server("--cdp", "--port", "0", token=token) as s:
            code = s.ask("/json/version")[0]
        return code, s.code

    yield "http-open", "Without a token the HTTP API reaches private addresses, never files", lambda: [((200, 200, 403), http())]
    yield "http-token", "With a token it wants the header and blocks private addresses", lambda: [((401, 403, 403), http("secret-1"))]
    yield "cdp", "serve --cdp takes port 0, and SIGTERM ends it with exit 0", lambda: [((200, 0), cdp())]
    yield "cdp-token", "With BLOOD_BROWSER_TOKEN set, discovery needs the token too", lambda: [((401, 0), cdp("secret-1"))]
    yield "loopback-only", "Another listen address is refused without a token", lambda: [(2, bb("serve", "--host", "0.0.0.0")[0])]


def free_port():
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    if "-h" in sys.argv or "--help" in sys.argv:
        sys.exit(__doc__)
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""
    try:
        version = bb("version")[1].strip()
    except FileNotFoundError:
        sys.exit("blood-browser isn't on PATH: see references/install.md")
    groups = [rendering, interaction, policy]
    if "not available" in bb("mcp", "--tools", "goto", stdin="")[2]:
        print("skipped: run, agent, mcp and servers (this build has page commands only)")
    else:
        groups += [tools, servers]
    held = changed = 0
    for group in groups:
        for name, claim, check in group():
            if only not in name:
                continue
            try:
                bad = [(want, got) for want, got in check() if want != got]
            except Exception as e:  # a check that can't run is a change too
                bad = [("the check to run", f"{type(e).__name__}: {e}")]
            if bad:
                changed += 1
                print(f"CHANGED {name}: {claim}")
                for want, got in bad:
                    print(f"        expected {want!r}, got {got!r}")
            else:
                held += 1
                print(f"ok      {name}")
    print(f"{version}: {held} statements hold, {changed} changed")
    sys.exit(1 if changed else 0)


if __name__ == "__main__":
    main()
