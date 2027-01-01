#!/usr/bin/env node
// Copies the component harness into an Angular CLI workspace as `bombadil/` and adds a `bombadil`
// configuration to the build and serve targets. Existing files are left alone.
//
//   node <skill>/scripts/setup-angular.mjs [--project <name>] [--dry-run]     in the workspace root
import { appendFileSync, existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const { values: options } = parseArgs({
  options: { project: { type: "string" }, "dry-run": { type: "boolean", default: false } },
});
const dryRun = options["dry-run"];
const templates = join(dirname(fileURLToPath(import.meta.url)), "../assets/angular");

function stop(message) {
  console.error(message);
  process.exit(1);
}

// --- Read the workspace -----------------------------------------------------------------------------

if (!existsSync("angular.json")) {
  stop("No angular.json here. Run this in the workspace root. For Nx, copy the templates by hand: see references/angular-components.md.");
}
let workspace;
try {
  workspace = JSON.parse(readFileSync("angular.json", "utf8"));
} catch (error) {
  stop(`angular.json is not plain JSON (${error.message}). Add the configuration by hand: see references/angular-components.md.`);
}

const applications = Object.keys(workspace.projects).filter((name) => workspace.projects[name].projectType === "application");
const name = options.project ?? (applications.length === 1 ? applications[0] : undefined);
if (!name || !workspace.projects[name]) stop(`Pass --project with one of: ${applications.join(", ")}`);

const targets = workspace.projects[name].architect ?? workspace.projects[name].targets;
const build = targets?.build;
const isApplicationBuilder = /:application$/.test(build?.builder ?? "");
if (!isApplicationBuilder && !/:browser(-esbuild)?$/.test(build?.builder ?? "")) {
  stop(`Unsupported builder ${build?.builder}. Add the configuration by hand: see references/angular-components.md.`);
}

const core = "node_modules/@angular/core";
if (!existsSync(core)) stop("@angular/core is not installed. Install the dependencies first.");
// Recent versions split the typings into chunks below `types/`.
const declarations = ["types", "."]
  .map((folder) => join(core, folder))
  .filter((folder) => existsSync(folder))
  .flatMap((folder) => readdirSync(folder).filter((file) => file.endsWith(".d.ts")).map((file) => readFileSync(join(folder, file), "utf8")))
  .join("\n");
const has = (provider) => new RegExp(`declare function ${provider}\\(`).test(declarations);
const major = Number(JSON.parse(readFileSync(join(core, "package.json"), "utf8")).version.split(".")[0]);

// --- Adapt the templates ----------------------------------------------------------------------------

// `polyfills` is a list of packages and files, or a single file that imports zone.js.
const polyfills = [build.options.polyfills ?? []].flat();
const usesZone = polyfills.some(
  (entry) => entry.includes("zone.js") || (existsSync(entry) && /^import ['"]zone\.js/m.test(readFileSync(entry, "utf8"))),
);
const check = "({ exhaustive: true, interval: 100 })";
const providers = [
  has("provideBrowserGlobalErrorListeners") && "provideBrowserGlobalErrorListeners()",
  has("provideCheckNoChangesConfig") && `provideCheckNoChangesConfig${check}`,
  has("provideExperimentalCheckNoChangesForDebug") && `provideExperimentalCheckNoChangesForDebug${check}`,
  // Zoneless became the default in Angular 21.
  usesZone && major >= 21 && "provideZoneChangeDetection()",
  !usesZone && major < 21 && has("provideZonelessChangeDetection") && "provideZonelessChangeDetection()",
  !usesZone && major < 21 && has("provideExperimentalZonelessChangeDetection") && "provideExperimentalZonelessChangeDetection()",
].filter(Boolean);

const adapted = {
  "harness/providers.ts": `${
    providers.length > 0 ? `import { ${providers.map((call) => call.split("(")[0]).join(", ")} } from '@angular/core';\n` : ""
  }import type { EnvironmentProviders, Provider } from '@angular/core';

/** What every scenario gets. Mirror the app: change detection mode, locale, translations, icons. */
export const sharedProviders: (Provider | EnvironmentProviders)[] = [
${providers.map((call) => (call.includes("CheckNoChanges") ? `  // Reports NG0100 for OnPush and zoneless components too, as a console error.\n  ${call},\n` : `  ${call},\n`)).join("")}];
`,
  "tsconfig.harness.json": `${JSON.stringify(
    {
      extends: relative("bombadil", build.options.tsConfig).replaceAll("\\", "/"),
      files: ["harness/main.ts"],
      include: [],
    },
    null,
    2,
  )}\n`,
};

// The harness has no server part. An option that the app does not set is left out, because older builders may not know it.
const withoutServer = isApplicationBuilder
  ? {
      ...(build.options.server && { server: false }),
      ...(build.options.ssr && { ssr: false }),
      ...(build.options.prerender && { prerender: false }),
      ...(build.options.outputMode && { outputMode: "static" }),
    }
  : {};

const configuration = {
  [isApplicationBuilder ? "browser" : "main"]: "bombadil/harness/main.ts",
  index: "bombadil/harness/index.html",
  tsConfig: "bombadil/tsconfig.harness.json",
  // The application builder adds `browser/` itself.
  outputPath: isApplicationBuilder ? "dist/bombadil" : "dist/bombadil/browser",
  // The harness is served from the root. With the base path of the app, its scripts would not load.
  baseHref: "/",
  // A development build: it has `window.ng` and Angular's development checks.
  optimization: false,
  extractLicenses: false,
  sourceMap: true,
  ...(isApplicationBuilder ? withoutServer : { buildOptimizer: false }),
};

// --- Write ------------------------------------------------------------------------------------------

const report = (verb, what) => console.log(`${(dryRun ? `would ${verb}` : verb).padEnd(13)} ${what}`);

const files = readdirSync(templates, { recursive: true, withFileTypes: true })
  .filter((entry) => entry.isFile())
  .map((entry) => relative(templates, join(entry.parentPath ?? entry.path, entry.name)).replaceAll("\\", "/"));
for (const file of files.sort()) {
  const target = join("bombadil", file);
  if (existsSync(target)) {
    report("keep", target);
    continue;
  }
  report("create", target);
  if (dryRun) continue;
  mkdirSync(dirname(target), { recursive: true });
  writeFileSync(target, adapted[file] ?? readFileSync(join(templates, file)));
}

const reference = `${name}:build:bombadil`;
const changes = [];
build.configurations ??= {};
if (!build.configurations.bombadil) {
  build.configurations.bombadil = configuration;
  changes.push("build");
}
if (targets.serve && !targets.serve.configurations?.bombadil) {
  const key = JSON.stringify(targets.serve).includes("browserTarget") ? "browserTarget" : "buildTarget";
  targets.serve.configurations = { ...targets.serve.configurations, bombadil: { [key]: reference } };
  changes.push("serve");
}
report(changes.length > 0 ? "update" : "keep", `angular.json (${name}: ${changes.join(", ") || "already configured"})`);
if (changes.length > 0 && !dryRun) writeFileSync("angular.json", `${JSON.stringify(workspace, null, 2)}\n`);

const ignored = existsSync(".gitignore") ? readFileSync(".gitignore", "utf8") : "";
if (!ignored.includes("/bombadil/out")) {
  report("update", ".gitignore (traces in /bombadil/out/)");
  if (!dryRun) appendFileSync(".gitignore", `${ignored === "" || ignored.endsWith("\n") ? "" : "\n"}/bombadil/out/\n`);
}

console.log(`
Angular ${major}, ${usesZone ? "with zone.js" : "zoneless"}, builder ${build.builder}
Next:
  npm install --save-dev @antithesishq/bombadil
  add bombadil/scenarios/<name>.scenario.ts, and list it in bombadil/scenarios/index.ts
  npx ng build ${applications.length > 1 ? `${name} ` : ""}--configuration bombadil && node bombadil/run.mjs <name>`);
