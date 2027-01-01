#!/usr/bin/env python3
"""Check the Angular setup, the campaign runner and the shared actions with stand-ins. Needs Node 24 or newer.

No network, browser, Angular or Bombadil. What these do with the harness needs a real campaign.
"""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
ASSETS = SKILL / "assets" / "angular"


def node(cwd, *args):
    return subprocess.run(["node", *map(str, args)], cwd=cwd, capture_output=True, text=True, timeout=60)


def write(path, text, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(mode)


def setup(tmp, builder, options, *args):
    """Run the setup in a minimal workspace and return its configuration for the harness."""
    write(tmp / "angular.json", json.dumps({"projects": {"shop": {"projectType": "application", "architect": {
        "build": {"builder": builder, "options": {"tsConfig": "tsconfig.app.json", **options}},
        "serve": {"builder": "x:dev-server"}}}}}))
    write(tmp / "node_modules/@angular/core/package.json", '{"version": "22.3.0"}')
    write(tmp / "node_modules/@angular/core/types/core.d.ts", "declare function provideCheckNoChangesConfig(x: any): any;")
    r = node(tmp, SKILL / "scripts" / "setup-angular.mjs", *args)
    assert r.returncode == 0, r.stderr
    return json.loads((tmp / "angular.json").read_text())["projects"]["shop"]["architect"]["build"].get("configurations", {}).get("bombadil")


def check_setup(tmp):
    application, webpack = "@angular/build:application", "@angular-devkit/build-angular:browser"
    server = {"server": "src/main.server.ts", "ssr": {"entry": "src/server.ts"}}
    keys = ("server", "ssr", "prerender", "outputMode")
    cases = [
        (application, {"baseHref": "/shop/"}, {}),
        (application, {**server, "outputMode": "server"}, {"server": False, "ssr": False, "outputMode": "static"}),
        (application, {**server, "prerender": True}, {"server": False, "ssr": False, "prerender": False}),
        (webpack, {"main": "src/main.ts"}, {}),
    ]
    for i, (builder, options, expected) in enumerate(cases):
        folder = tmp / f"app{i}"
        assert setup(folder, builder, options, "--dry-run") is None and not (folder / "bombadil").exists(), "a dry run writes nothing"
        got = setup(folder, builder, options)
        assert got.get("baseHref") == "/", "the harness is served from the root"
        assert {k: got[k] for k in keys if k in got} == expected, (options, got)
        assert (folder / "bombadil/specs/lifecycle.ts").is_file()
    print("PASS: setup-angular.mjs configures a harness without base path and server")


# Asks the harness server for a malformed address first, then reports two violations from different runs.
STUB = """#!/usr/bin/env node
const url = process.argv.find((arg) => arg.startsWith("http"));
const status = [];
for (const path of ["/%", "/"]) status.push(await fetch(new URL(url).origin + path).then((r) => r.status, () => "down"));
if (String(status) !== "404,200") { console.error("error: server answered " + status); process.exit(1); }
console.log("Violated properties (and their run IDs):\\n\\nnoConsoleErrors: 0, 2\\ntotalIsRight: 1\\n\\n  bombadil browser inspect x-0.bin");
process.exit(2);
"""


def check_runner(tmp):
    write(tmp / "package.json", '{"type": "module"}')
    write(tmp / "dist/bombadil/browser/index.html", "<p>harness</p>")
    write(tmp / "bombadil/scenarios/cart.scenario.ts", "")
    write(tmp / "node_modules/.bin/bombadil", STUB, 0o755)
    shutil.copy(ASSETS / "run.mjs", tmp / "bombadil")
    r = node(tmp, "bombadil/run.mjs", "cart", "--port", "43187")
    assert r.returncode == 2, r.stdout + r.stderr
    assert "violated: noConsoleErrors, totalIsRight" in r.stdout, r.stdout
    commands = [line for line in r.stdout.splitlines() if "browser shrink" in line]
    for command, name, run in zip(commands, ("noConsoleErrors", "totalIsRight"), (0, 1)):
        assert f"--property {name} " in command and f"cart.lifecycle-{run}.bin " in command \
            and f"cart.lifecycle-{run}-{name}-shrunk.bin " in command, command
    assert len(commands) == 2, commands
    print("PASS: run.mjs survives a malformed address and prints one shrink command per property")


PACKAGE = {"": "export const always = (f) => f; export const eventually = (f) => ({ within: (n, unit) => ({ f, n, unit }) });",
           "browser": """export const queries = [], handlers = {};
export const extract = (query) => { const cell = { current: null, query, map: () => cell }; queries.push(cell); return cell; };
export const actions = (generate) => generate; export const weighted = (value) => value; export const getFingerprint = () => ({});
export const registerCustomAction = (name, handler) => { handlers[name] = handler; return (...args) => ({ name, args }); };""",
           "browser/dom": """export class Viewport {} export class ClickablePoints { get() { return { x: 1, y: 1 }; } }
export const isVisible = () => true; export const queryAll = (body) => body.elements;""",
           "browser/defaults/actions": "export const clicks = 0, hovers = 0, scroll = 0;",
           "browser/defaults/properties": "export const noConsoleErrors = 0, noUncaughtExceptions = 0, noUnhandledPromiseRejections = 0;"}
SPEC_TEST = """import assert from "node:assert";
import { handlers, queries } from "@antithesishq/bombadil/browser";
class Field {
  #value = ""; type = "date"; events = [];
  constructor(...matching) { this.matching = matching; }
  get value() { return this.#value; } set value(v) { this.#value = v; }
  matches(selector) { return selector.split(",").some((s) => this.matching.includes(s.trim())); }
  focus() {} dispatchEvent(event) { this.events.push(event.type); }
}
globalThis.HTMLInputElement = Field; globalThis.HTMLSelectElement = class extends Field {};
await import("./specs/lib/controls.ts");

// React: an own property that remembers what it saw. Setting the native value must not pass through it.
const controlled = new Field(); let seen = "";
Object.defineProperty(controlled, "value", { get: () => seen, set: (v) => { seen = v; } });
await handlers.pick({ body: { elements: [controlled] } }, {}, 0, "2024-02-29");
assert.equal(Object.getOwnPropertyDescriptor(Field.prototype, "value").get.call(controlled), "2024-02-29");
assert.equal(seen, ""); assert.deepEqual(controlled.events, ["input", "change"]);

const select = new HTMLSelectElement(); const option = (value, off) => ({ value, disabled: false, matches: (s) => s === ":disabled" && off });
select.options = [option("in a disabled group", true), option("b", false)];
const readonly = new Field("input[readonly]:not([type=color])"), disabled = new Field(":disabled");
const choices = queries.at(-1).query({ document: { body: { elements: [readonly, disabled, select] } }, window: {} });
assert.deepEqual(choices, [{ index: 2, value: "b" }]);

const { harnessMounts } = await import("./specs/lifecycle.ts"); const { harness } = await import("./specs/lib/harness.ts");
const mounts = (state) => { harness.current = state; return harnessMounts.f(); };
assert.deepEqual([null, { mounted: false, cycles: 0 }, { mounted: true, cycles: 0 }, { mounted: false, cycles: 1 }].map(mounts), [false, false, true, true]);
assert.deepEqual([harnessMounts.n, harnessMounts.unit], [10, "seconds"]);
"""


def check_specs(tmp):
    package = tmp / "node_modules/@antithesishq/bombadil"
    for name, source in PACKAGE.items():
        write(package / name / "index.js", source)
    write(package / "package.json", json.dumps({"type": "module", "exports": {
        "./" + name if name else ".": "./" + os.path.join(name, "index.js") for name in PACKAGE}}))
    write(tmp / "package.json", '{"type": "module"}')
    shutil.copytree(ASSETS / "specs", tmp / "specs")
    write(tmp / "test.mjs", SPEC_TEST)
    r = node(tmp, "test.mjs")
    assert r.returncode == 0, r.stderr
    print("PASS: pick() reaches controlled fields, offers only possible choices, and a harness has to mount")


def main():
    with tempfile.TemporaryDirectory(prefix="bombadil-tests-") as folder:
        check_setup(Path(folder) / "setup")
        check_runner(Path(folder) / "runner")
        check_specs(Path(folder) / "specs")


if __name__ == "__main__":
    main()
