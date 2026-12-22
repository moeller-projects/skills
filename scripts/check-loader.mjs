import { readFileSync, readdirSync } from "node:fs";
import { resolve } from "node:path";
import { loadSkillsFromDir } from "@earendil-works/pi-coding-agent";

const source = resolve("skills");
const dir = process.argv[2] ? resolve(process.argv[2]) : source;
const expected = readdirSync(source, { withFileTypes: true })
  .filter(entry => entry.isDirectory()).map(entry => entry.name).sort();
const { skills, diagnostics } = loadSkillsFromDir({ dir, source: "project" });
const actual = skills.map(skill => skill.name).sort();
const wrongPolicy = skills.filter(skill => {
  const manifest = JSON.parse(readFileSync(resolve(source, skill.name, "metadata.json"), "utf8"));
  return skill.disableModelInvocation !== (dir !== source && manifest.invocation === "user");
}).map(skill => skill.name);
if (!expected.length || diagnostics.length || wrongPolicy.length || JSON.stringify(actual) !== JSON.stringify(expected)
    || skills.some(skill => !skill.description?.trim())) {
  console.error({ diagnostics, expected, actual, wrongPolicy });
  process.exitCode = 1;
} else {
  console.log(`Pi loaded all ${actual.length} skills with descriptions and expected invocation settings.`);
}
