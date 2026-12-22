#!/usr/bin/env bun
// Measure first-turn skill opens in isolated Pi sessions. Uses live model quota.
// The only available tool reads an in-memory copy of a catalog entrypoint.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join, resolve } from "node:path";
import { parseArgs } from "node:util";
import {
  createAgentSession, createReadTool, DefaultResourceLoader, loadSkillsFromDir,
  ModelRuntime, SessionManager, SettingsManager,
} from "@earendil-works/pi-coding-agent";

const { values } = parseArgs({ options: {
  model: { type: "string" }, ref: { type: "string" }, runs: { type: "string" },
  "include-empty": { type: "boolean" }, "dry-run": { type: "boolean" },
  out: { type: "string", default: "evals/captures" },
}});
const runs = Number(values.runs);
const [provider, modelId] = (values.model ?? "").split("/");
if (!provider || !modelId || !/^[a-f0-9]{7,40}$/.test(values.ref ?? "") ||
    !Number.isSafeInteger(runs) || runs < 1) {
  throw Error("Specify --model provider/id --ref COMMIT --runs N [--include-empty] [--out DIR] [--dry-run]");
}
const git = (...args) => execFileSync("git", args, { encoding: "utf8" });
const ref = git("rev-parse", "--verify", values.ref + "^{commit}").trim();
const cases = JSON.parse(readFileSync("evals/triggers.json", "utf8"));
const cwd = resolve("/fixture");
const runtime = await ModelRuntime.create({ modelsPath: null, refreshOnCreate: false, allowModelNetwork: false });
const model = runtime.getModel(provider, modelId);
if (!model) throw Error("Unknown Pi model: " + values.model);

function catalog(previous) {
  const parent = resolve(tmpdir());
  const dir = mkdtempSync(join(parent, "pi-routing-"));
  const contents = new Map();
  try {
    const files = previous ? git("ls-tree", "-r", "--name-only", ref, "skills").split("\n") :
      readdirSync("skills", { recursive: true }).map(p => `skills/${p.replaceAll("\\", "/")}`);
    const paths = files.filter(p => /^skills\/(?:[^/]+\/)?[^/]+\/SKILL\.md$/.test(p));
    for (const path of paths.sort()) {
      const name = basename(dirname(path));
      if (!/^[a-z0-9-]+$/.test(name)) throw Error("Invalid skill name");
      const source = p => previous ? git("show", ref + ":" + p) : readFileSync(p, "utf8");
      let text = source(path).replaceAll("\r\n", "\n");
      if (previous && name === "test-strategy") {
        text = text.replace(/^description: (Plan resilient .*)$/m, (_, v) => "description: " + JSON.stringify(v));
      }
      if (JSON.parse(source(`${dirname(path)}/metadata.json`)).invocation === "user" &&
          !/^disable-model-invocation:/m.test(text.split("---", 2)[1])) {
        text = text.replace(/^---\n/, "---\ndisable-model-invocation: true\n");
      }
      mkdirSync(join(dir, name));
      writeFileSync(join(dir, name, "SKILL.md"), text);
      contents.set(resolve(cwd, "skills", name, "SKILL.md"), Buffer.from(text));
    }
    const { skills, diagnostics } = loadSkillsFromDir({ dir, source: "project" });
    if (diagnostics.length || skills.length !== paths.length) throw Error("Unexpected Pi loader diagnostics");
    for (const skill of skills) {
      skill.baseDir = join(cwd, "skills", skill.name);
      skill.filePath = join(skill.baseDir, "SKILL.md").replaceAll("\\", "/");
    }
    return { contents, skills: skills.filter(s => !s.disableModelInvocation).sort((a,b) => a.name.localeCompare(b.name)) };
  } finally {
    if (dirname(dir) !== parent || !basename(dir).startsWith("pi-routing-")) throw Error("Unexpected fixture directory");
    rmSync(dir, { recursive: true });
  }
}

const catalogs = { old: catalog(true), new: catalog(false) };
if (values["include-empty"]) catalogs.empty = { contents: new Map(), skills: [] };
const arms = Object.keys(catalogs);
const captures = Object.fromEntries(arms.map(a => [a, Object.fromEntries(cases.map(c => [c.id, []]))]));
const metadata = {
  ref, model: values.model, runs, method: "Pi first assistant turn, only read enabled, fresh session per prompt",
  baselineFix: "Quote test-strategy description", promptHashes: {},
  prompts: createHash("sha256").update(JSON.stringify(cases.map(c => c.prompt))).digest("hex"),
};

async function trial(arm, prompt, dryRun) {
  const { skills, contents } = catalogs[arm];
  const settingsManager = SettingsManager.inMemory();
  const resourceLoader = new DefaultResourceLoader({
    cwd, agentDir: cwd, settingsManager, noExtensions: true, noContextFiles: true,
    noSkills: true, noPromptTemplates: true, noThemes: true,
  });
  resourceLoader.getSkills = () => ({ skills, diagnostics: [] });
  const sessionManager = SessionManager.inMemory(cwd);
  const { session } = await createAgentSession({
    cwd, agentDir: cwd, sessionManager, settingsManager, resourceLoader,
    modelRuntime: runtime, model, tools: ["read"], thinkingLevel: "low",
  });
  try {
    // Drop Pi's local documentation paths. Never submit tool results or allow an action loop.
    const systemPrompt = session.systemPrompt.replace(/<docs>[\s\S]*?<\/docs>/, "");
    if ((systemPrompt.match(/<skill>/g) ?? []).length !== skills.length ||
        session.getActiveToolNames().join() !== "read" || /[\\/]Users[\\/]|[\\/]home[\\/]/i.test(systemPrompt)) {
      throw Error("Unexpected session context or tools");
    }
    metadata.promptHashes[arm] = createHash("sha256").update(systemPrompt).digest("hex");
    const opened = new Set();
    function lookup(path) {
      const file = contents.get(resolve(path));
      if (!file) throw Error("Outside fixture");
      return file;
    }
    const read = createReadTool(cwd, { operations: {
      access: async path => { lookup(path); }, detectImageMimeType: async () => null,
      readFile: async path => {
        const bytes = lookup(path);
        opened.add(basename(dirname(path)));
        return bytes;
      },
    } });
    if (dryRun) {
      if (skills.length) await read.execute("test", { path: skills[0].filePath });
      if (opened.size !== Math.min(skills.length, 1)) throw Error("Fixture read failed");
      return;
    }
    const response = await runtime.completeSimple(model, {
      systemPrompt, messages: [{ role: "user", content: prompt, timestamp: Date.now() }],
      tools: [{ name: read.name, description: read.description, parameters: read.parameters }],
    }, { sessionId: session.sessionId, reasoning: "low", maxTokens: 1024, maxRetries: 0, timeoutMs: 90000 });
    if (!["stop", "toolUse"].includes(response.stopReason)) {
      throw Error(`Model response ${response.stopReason}: ${response.errorMessage?.slice(0, 180) ?? ""}`);
    }
    for (const call of response.content) {
      if (call.type !== "toolCall" || call.name !== "read" || typeof call.arguments.path !== "string") continue;
      if (contents.has(resolve(cwd, call.arguments.path))) await read.execute(call.id, call.arguments);
    }
    return [...opened];
  } finally {
    session.dispose();
  }
}

for (const arm of arms) {
  await trial(arm, "", true);
  console.log(arm, catalogs[arm].skills.length, "visible skills");
}
const jobs = [];
for (let run = 0; run < runs; run++) {
  for (const [i, c] of cases.entries()) {
    for (let j = 0; j < arms.length; j++) jobs.push([arms[(i + j + run) % arms.length], c]);
  }
}
console.log(jobs.length, "sessions", values["dry-run"] ? "(dry run)" : "");
if (!values["dry-run"]) {
  const out = values.out;
  if (existsSync(out)) throw Error("Choose a fresh --out directory");
  mkdirSync(out, { recursive: true });
  const save = (name, data) => writeFileSync(join(out, name + ".json"), JSON.stringify(data, null, 2) + "\n");
  save("run", metadata);
  let done = 0, failed;
  async function worker() {
    while (jobs.length && !failed) {
      const [arm, c] = jobs.shift();
      try {
        const opened = await trial(arm, c.prompt, false);
        captures[arm][c.id].push(opened);
        save(arm, captures[arm]);
        if (++done % 20 === 0 || !jobs.length) console.log(done, "completed");
      } catch (e) {
        failed = e;
      }
    }
  }
  await Promise.all(Array.from({ length: 4 }, worker));
  await runtime.settleCredentialWrites();
  if (failed) throw failed;
}
