#!/usr/bin/env node
// Fuzzes every component scenario, or every story of a static Storybook. Works with Node 20+ and Bun.
//
//   node bombadil/run.mjs                                  all scenarios
//   node bombadil/run.mjs product-search                   one scenario
//   node bombadil/run.mjs --storybook storybook-static     every story
//   node bombadil/run.mjs --serve                          only serve, to reproduce or shrink
//   Options: --fuzz 1m  --run 15s  --parallelism 4  --port 4310  --no-sandbox
//
// Exit code like Bombadil: 0 passed, 1 error, 2 violation.
import { execFile } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, readdirSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { createServer } from "node:http";
import { dirname, extname, join, normalize, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const here = dirname(fileURLToPath(import.meta.url));
const root = dirname(here);
const { values: options, positionals: only } = parseArgs({
  allowPositionals: true,
  options: {
    storybook: { type: "string" },
    fuzz: { type: "string", default: "1m" },
    run: { type: "string", default: "15s" },
    parallelism: { type: "string", default: "4" },
    port: { type: "string", default: "4310" },
    "no-sandbox": { type: "boolean", default: false },
    serve: { type: "boolean", default: false },
  },
});

const site = options.storybook ?? join(root, "dist/bombadil/browser");
if (!existsSync(join(site, "index.html"))) {
  console.error(`No build in ${site}. Build it first, for example: npx ng build --configuration bombadil`);
  process.exit(1);
}

const origin = `http://localhost:${options.port}`;
const targets = options.storybook ? stories() : scenarios();
if (targets.length === 0) {
  console.error(`Nothing matches ${only.join(", ")}`);
  process.exit(1);
}

const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".woff2": "font/woff2" };
const server = createServer(async (request, response) => {
  try {
    // Throws for a malformed address such as `/%`, which a fuzzed page can request.
    const path = normalize(decodeURIComponent(new URL(request.url, origin).pathname));
    const file = join(site, path.endsWith("/") ? `${path}index.html` : path);
    response.setHeader("content-type", TYPES[extname(file)] ?? "application/octet-stream");
    response.end(await readFile(file));
  } catch {
    response.writeHead(404).end();
  }
});
// A fixed port, because the reproduce command that Bombadil prints contains the URL.
await new Promise((resolve) => {
  server.once("error", ({ message }) => {
    console.error(`${message}. Pass another --port.`);
    process.exit(1);
  });
  server.listen(Number(options.port), "localhost", resolve);
});

if (options.serve) {
  console.log(`Serving ${site} at ${origin}`);
  await new Promise(() => {});
}

const out = join(here, "out", new Date().toISOString().replace(/[:.]/g, "-"));
mkdirSync(out, { recursive: true });
const binary = join(root, "node_modules/.bin/bombadil");
const quote = (value) => (/^[\w@%+=:,./-]+$/.test(value) ? value : `'${value.replaceAll("'", `'\\''`)}'`);
// Virtual time fires debounces and delays at once, which makes recorded runs reproducible. The policy
// "Advance" would also fire the timeouts of requests that are still loading.
const shared = ["--headless", "--no-screenshots", "--chrome-virtual-time-policy", "PauseIfNetworkFetchesPending", ...(options["no-sandbox"] ? ["--no-sandbox"] : [])];

let worst = 0;
for (const { name, url, spec, flags = [] } of targets) {
  const trace = relative(root, join(out, `${name}.bin`));
  const args = ["browser", "fuzz", ...shared, ...flags, "--exit-on-violation", "--parallelism", options.parallelism, "--time-limit-fuzz", options.fuzz, "--time-limit-run", options.run, "--output-path", trace, url, spec];
  const { code, output } = await new Promise((resolve) =>
    execFile(binary, args, { cwd: root, maxBuffer: 1 << 28 }, (error, stdout, stderr) =>
      resolve({ code: error ? (error.code ?? 1) : 0, output: `${stdout}\n${stderr || (error?.message ?? "")}` }),
    ),
  );
  const plain = output.replace(/\x1b\[[0-9;]*[A-Za-z]/g, "");
  console.log(`${code === 0 ? "ok  " : code === 2 ? "FAIL" : "ERR "} ${name}`);
  if (code === 2) {
    // Lines such as "noConsoleErrors: 0, 2" name the runs that violated a property.
    const report = plain.slice(plain.lastIndexOf("Violated properties"));
    const violated = [...report.matchAll(/^([A-Za-z_$][\w$]*): (\d+)/gm)];
    console.log(`     violated: ${violated.map(([, property]) => property).join(", ")}`);
    // One command for each property, because Bombadil shrinks a trace for a single one.
    for (const [, property, run] of violated) {
      const found = trace.replace(/\.bin$/, `-${run}`);
      const shrink = ["browser", "shrink", ...shared, ...flags, "--property", property, "--trace", `${found}.bin`, "--output-path", `${found}-${property}-shrunk.bin`, url, spec];
      console.log(`     shrink:   npx bombadil ${shrink.map(quote).join(" ")}`);
    }
    console.log(`     (while this runs: node bombadil/run.mjs --serve${options.storybook ? ` --storybook ${quote(options.storybook)}` : ""} --port ${options.port})`);
  } else if (code !== 0) {
    const lines = plain.split("\n").filter(Boolean);
    const errors = lines.filter((line) => /error|exists|panicked/i.test(line)).slice(0, 5);
    console.log((errors.length > 0 ? errors : lines.slice(-5)).map((line) => `     ${line}`).join("\n"));
  }
  worst = code === 2 || worst === 2 ? 2 : code === 0 ? worst : 1;
}
server.close();
process.exit(worst);

function scenarios() {
  return readdirSync(join(here, "scenarios"))
    .filter((file) => file.endsWith(".scenario.ts"))
    .map((file) => file.replace(".scenario.ts", ""))
    .filter((name) => only.length === 0 || only.includes(name))
    .flatMap((name) => {
      const specs = ["lifecycle", ...(existsSync(join(here, "specs", `${name}.ts`)) ? [name] : [])];
      return specs.map((spec) => ({
        name: spec === name ? name : `${name}.${spec}`,
        url: `${origin}/?scenario=${name}`,
        spec: `bombadil/specs/${spec}.ts`,
      }));
    });
}

function stories() {
  const { entries } = JSON.parse(readFileSync(join(site, "index.json"), "utf8"));
  return Object.values(entries)
    .filter(({ type, id }) => type === "story" && (only.length === 0 || only.includes(id)))
    .map(({ id }) => ({
      name: id,
      url: `${origin}/iframe.html?id=${id}&viewMode=story`,
      spec: "bombadil/specs/story.ts",
      flags: ["--allow-url", `${origin}/iframe.html?id=${id}*`],
    }));
}
