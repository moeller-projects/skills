#!/usr/bin/env python3
"""Check bb_read.py and bb_cdp.sh against a stand-in for the browser. No network, no installation.

scripts/bb_selftest.py covers the other half: whether the real browser behaves as the skill says.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SITE = "https://app.example"

# Answers the two calls that the helpers make: a page command with --urls-file, and `serve --cdp`.
STUB = '''#!/usr/bin/env python3
import json, os, sys, time
if sys.argv[1] == "serve":
    print("DevTools listening on ws://127.0.0.1:40000/devtools", flush=True)
    time.sleep(60)
pages = json.loads(os.environ["STUB_PAGES"])
for url in open(sys.argv[sys.argv.index("--urls-file") + 1]).read().split():
    print(json.dumps({"url": url, "status": 200, "title": "", "notes": [], **pages[url]}))
'''
PROSE = "This paragraph explains how to solve the problem in your own pipeline. " * 60
AKAMAI = "You don't have permission to access this server.\n\nReference #18.2d351ab8.1557333295.a4e16ab"

# name, kind, requested path, answer, exit code, reason
CASES = [
    ("content", "markdown", "/a", {"title": "Guide", "content": "# Guide\n"}, 0, "ok"),
    ("not found", "markdown", "/a", {"status": 404, "title": "Nope", "content": "no\n"}, 10, "http_status"),
    ("empty", "text", "/a", {"content": " \n"}, 12, "empty"),
    ("blocked", "text", "/a", {"error": {"code": "blocked", "message": "private"}}, 4, "blocked"),
    # Logins
    ("redirect to login", "markdown", "/account", {"url": SITE + "/login", "title": "Welcome", "content": "Log in\n"}, 13, "login_page"),
    ("redirect to login host", "links", "/account", {"url": "https://login.example.com/x", "data": []}, 13, "login_page"),
    ("login in place", "markdown", "/account", {"title": "Sign in to App · App", "content": "Name\n"}, 13, "login_page"),
    ("requested login", "markdown", "/login", {"title": "Sign in", "content": "Name\n"}, 0, "ok"),
    ("article about logins", "markdown", "/help", {"title": "Login - Docs", "content": PROSE}, 0, "ok"),
    ("login in a title", "markdown", "/help", {"title": "Login errors in App", "content": "Short\n"}, 0, "ok"),
    # Pages that aren't ready
    ("only loading", "text", "/a", {"content": "Loading...\n"}, 12, "still_loading"),
    ("menu and loading", "markdown", "/a", {"content": "[Home](https://app.example/)\n\nLoading...\n\n(c) 2027\n"}, 12, "still_loading"),
    ("loading as html", "html", "/a", {"content": "<title>App</title><div>Loading...</div><script>let x = 1</script>"}, 12, "still_loading"),
    ("one late widget", "markdown", "/a", {"content": PROSE + "\n\nLoading...\n"}, 0, "ok"),
    # Bot checks and ordinary pages with similar words
    ("bot check", "text", "/a", {"title": "Just a moment...", "content": "Performing security verification\n"}, 11, "bot_check"),
    ("bot check title", "links", "/a", {"title": "Attention Required! | Cloudflare", "data": []}, 11, "bot_check"),
    ("akamai block", "markdown", "/a", {"status": 403, "title": "Access Denied", "content": AKAMAI}, 11, "bot_check"),
    ("ordinary 403", "markdown", "/a", {"status": 403, "title": "Access Denied", "content": "Ask your admin.\n"}, 10, "http_status"),
    ("article about 403", "markdown", "/a", {"title": "Access denied errors in Azure Pipelines - Docs", "content": PROSE}, 0, "ok"),
    ("article with a bot title", "markdown", "/a", {"title": "Just a moment | Essays", "content": PROSE}, 0, "ok"),
]


def read(env, pages, *args, stdin=None):
    env = {**env, "STUB_PAGES": json.dumps(pages)}
    return subprocess.run([sys.executable, str(SCRIPTS / "bb_read.py"), *args], input=stdin, env=env,
                          capture_output=True, text=True, timeout=30)


def check_judgement(env):
    for name, kind, path, answer, code, reason in CASES:
        r = read(env, {SITE + path: answer}, "--as", kind, SITE + path)
        got = (r.returncode, r.stderr.split(" ")[0])
        assert got == (code, reason), f"{name}: expected {(code, reason)}, got {got}\n{r.stderr}"
        assert bool(r.stdout) == (code == 0), f"{name}: only usable content belongs on stdout"
    print(f"PASS: bb_read.py judges {len(CASES)} pages")


def check_lists(env, tmp):
    pages = {SITE + "/a": {"content": "A\n"}, SITE + "/b": {"status": 404, "content": "B\n"}}
    text = f"\ufeff# list\n{SITE}/a\n\n{SITE}/b\n"
    (tmp / "urls.txt").write_text(text, encoding="utf-8")
    for source, stdin in ((str(tmp / "urls.txt"), None), ("-", text)):
        r = read(env, pages, "--urls-file", source, stdin=stdin)
        rows = [json.loads(x) for x in r.stdout.splitlines()]
        assert r.returncode == 10 and [(x["input"], x["ok"]) for x in rows] == [(SITE + "/a", True), (SITE + "/b", False)], r
    (tmp / "latin.txt").write_bytes(b"\xff\xfe\xe9")
    for bad in (tmp / "missing.txt", tmp / "latin.txt"):
        r = read(env, pages, "--urls-file", str(bad))
        assert r.returncode == 3 and "Traceback" not in r.stderr, r
    print("PASS: bb_read.py reads lists from files and stdin, and exits 3 for a bad one")


def check_server(env):
    def cdp(action, **extra):
        return subprocess.run(["bash", str(SCRIPTS / "bb_cdp.sh"), action], env={**env, **extra},
                              capture_output=True, text=True, timeout=30)

    strict = {"BLOOD_BROWSER_TOKEN": "dummy"}
    url = "http://127.0.0.1:40000\n"
    try:
        assert cdp("start").stdout == url and cdp("start").stdout == url, "start is repeatable"
        refused = cdp("start", **strict)
        assert refused.returncode == 1 and not refused.stdout and "without a token" in refused.stderr, refused
        assert cdp("stop").returncode == 0 and cdp("status").returncode == 3, "stop ends the server"
        assert cdp("start", **strict).stdout == url and cdp("start", **strict).stdout == url, "token mode is repeatable"
    finally:
        cdp("stop")
    print("PASS: bb_cdp.sh never returns an open server in token mode")


def main():
    with tempfile.TemporaryDirectory(prefix="bb-tests-") as folder:
        tmp = Path(folder)
        stub = tmp / "bin" / "blood-browser"
        stub.parent.mkdir()
        stub.write_text(STUB, encoding="utf-8")
        stub.chmod(0o755)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("BLOOD_BROWSER", "BB_"))}
        env |= {"PATH": f"{stub.parent}{os.pathsep}{env['PATH']}", "XDG_RUNTIME_DIR": str(tmp)}
        check_judgement(env)
        check_lists(env, tmp)
        check_server(env)


if __name__ == "__main__":
    main()
