import { globSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { loadSkillsFromDir } from "@earendil-works/pi-coding-agent";

const root = resolve(import.meta.dirname, "..");
const dir = process.argv[2] ? resolve(process.argv[2]) : resolve(root, "skills");
const expected = Object.keys(JSON.parse(readFileSync(resolve(root, "catalog.json"), "utf8")).skills).sort();

// skills --copy omits metadata.json. Always compare Pi's flags with the source manifests.
const expectedFlags = new Map();
for (const path of globSync("skills/*/*/metadata.json", { cwd: root })) {
  const { name, invocation } = JSON.parse(readFileSync(resolve(root, path), "utf8"));
  if (expectedFlags.has(name)) throw new Error(`Duplicate source manifest for ${name}`);
  expectedFlags.set(name, invocation === "user");
}

const { skills, diagnostics } = loadSkillsFromDir({ dir, source: "project" });
const actual = skills.map(skill => skill.name).sort();
const wrongPolicy = skills.filter(skill => skill.disableModelInvocation !== expectedFlags.get(skill.name))
  .map(skill => skill.name);
if (!expected.length || diagnostics.length || wrongPolicy.length || JSON.stringify(actual) !== JSON.stringify(expected)
    || skills.some(skill => !skill.description?.trim())) {
  console.error({ diagnostics, expected, actual, wrongPolicy });
  process.exitCode = 1;
} else {
  const visible = skills.filter(skill => !skill.disableModelInvocation).length;
  console.log(`Pi loaded all ${actual.length} skills with descriptions and expected invocation settings. ${visible} visible to the model.`);
}
