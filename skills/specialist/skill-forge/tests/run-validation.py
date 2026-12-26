#!/usr/bin/env python3
"""Exercise frontmatter, manifest, discovery, and optional packaging behavior.

The optional --include-packaging flag creates disposable archives.
"""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_DIR / "scripts"
spec = importlib.util.spec_from_file_location("forge_validator", SCRIPTS / "validate_skill.py")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)
manifest_spec = importlib.util.spec_from_file_location("forge_manifests", SCRIPTS / "sync_manifests.py")
manifests = importlib.util.module_from_spec(manifest_spec)
manifest_spec.loader.exec_module(manifests)
readme_spec = importlib.util.spec_from_file_location("forge_readme", SCRIPTS / "sync_readme.py")
readme = importlib.util.module_from_spec(readme_spec)
readme_spec.loader.exec_module(readme)
lint_spec = importlib.util.spec_from_file_location("forge_repo_lint", SCRIPTS / "repo_lint.py")
repo_lint = importlib.util.module_from_spec(lint_spec)
lint_spec.loader.exec_module(repo_lint)
INCLUDE_PACKAGING = "--include-packaging" in sys.argv


class ForgeValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.skill = Path(self.temp.name) / "example-skill"
        self.skill.mkdir()
        self.frontmatter = {
            "name": "example-skill",
            "description": "Use when collecting a complete inventory of supported example resources.",
            "metadata": {"title": "Example", "version": "1.0.0", "summary": "Collect resources.", "invocation": "model"},
        }
        self.manifest = {"name": "example-skill", **self.frontmatter["metadata"]}
        self.save()

    def save(self, links=""):
        rows = ["---"]
        for key, value in self.frontmatter.items():
            if isinstance(value, dict):
                rows.append(key + ":")
                rows.extend("  " + child + ": " + json.dumps(item) for child, item in value.items())
            else:
                rows.append(key + ": " + json.dumps(value))
        rows.extend(["---", "# Example", links])
        (self.skill / "SKILL.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
        (self.skill / "metadata.json").write_text(json.dumps(self.manifest), encoding="utf-8")

    def report(self):
        return validator.validate_skill(self.skill)

    def test_invocation_policy_matches_both_harness_settings(self):
        flag = "disable-model-invocation"
        policy = self.skill / "agents/openai.yaml"
        policy.parent.mkdir()
        for value in (True, False):
            self.assertIs(validator._minimal_yaml(f"{flag}: {json.dumps(value)}")[flag], value)
        for invocation, disabled, implicit, error in (
            ("user", True, False, None),
            ("user", None, False, flag),
            ("user", False, False, flag),
            ("user", "true", False, flag),
            ("user", True, None, "agents/openai.yaml"),
            ("user", True, True, "agents/openai.yaml"),
            ("user", True, "false", "agents/openai.yaml"),
            ("model", True, None, flag),
            ("model", False, False, "agents/openai.yaml"),
            ("model", None, None, None),
        ):
            with self.subTest(invocation=invocation, disabled=disabled, implicit=implicit):
                self.frontmatter["metadata"]["invocation"] = self.manifest["invocation"] = invocation
                if disabled is None:
                    self.frontmatter.pop(flag, None)
                else:
                    self.frontmatter[flag] = disabled
                if implicit is None:
                    policy.unlink(missing_ok=True)
                else:
                    policy.write_text(f"policy:\n  allow_implicit_invocation: {json.dumps(implicit)}\n", encoding="utf-8")
                self.save()
                errors = self.report()["errors"]
                if error:
                    self.assertIn(error, " ".join(errors))
                else:
                    self.assertEqual(errors, [])

    def test_plain_yaml_separators(self):
        for value in ("Plan coverage: select levels", "Read ticket #42"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validator._minimal_yaml("description: " + value)
                for quote in ("'", '"'):
                    raw = "description: " + quote + value + quote
                    self.assertEqual(validator._minimal_yaml(raw)["description"], value)
        self.assertEqual(validator._minimal_yaml("url: https://example.org/#intro")["url"],
                         "https://example.org/#intro")
        with self.assertRaises(ValueError):
            validator.parse_frontmatter("---\ndescription: Plan coverage: select levels\n---\n")

    def test_valid_manifest_and_conditional_resources(self):
        for folder in ("rules", "tests", "evals", "examples"):
            (self.skill / folder).mkdir()
            (self.skill / folder / "resource.txt").write_text("resource", encoding="utf-8")
        self.save("\n".join(f"- `{folder}/resource.txt` — read when checking {folder}." for folder in ("rules", "tests", "evals", "examples")))
        self.assertEqual(self.report(), {"errors": [], "warnings": []})

    def test_each_manifest_identity_field_must_match(self):
        for key in ("name", "title", "version", "summary", "invocation"):
            with self.subTest(field=key):
                original = self.manifest[key]
                self.manifest[key] = "different"
                self.save()
                self.assertTrue(self.report()["errors"])
                self.manifest[key] = original

    def test_metadata_values_and_tool_types_are_checked(self):
        for metadata in ({"metadata": {"version": 7}}, {"allowed-tools": ["Read"]}):
            with self.subTest(frontmatter=metadata):
                self.assertTrue(validator.check_metadata_fields(metadata))
        self.frontmatter["metadata"]["version"] = 7
        self.save()
        self.assertTrue(self.report()["errors"])
        self.frontmatter["metadata"]["version"] = "1.0.0"
        self.frontmatter["compatibility"] = ""
        self.save()
        self.assertTrue(self.report()["errors"])

    def test_read_only_tool_declaration_must_match_manifest(self):
        self.frontmatter["allowed-tools"] = "Read Bash(git:*)"
        self.manifest["allowed_tools"] = ["Read"]
        self.save()
        self.assertTrue(self.report()["errors"])
        self.manifest["allowed_tools"].append("Bash(git:*)")
        self.save()
        self.assertFalse(self.report()["errors"])

    def test_rules_tests_and_evals_are_not_hidden_from_discovery(self):
        for folder in ("rules", "tests", "evals", "examples"):
            with self.subTest(folder=folder):
                directory = self.skill / folder
                directory.mkdir()
                resource = directory / "resource.txt"
                resource.write_text("resource", encoding="utf-8")
                self.assertTrue(self.report()["warnings"])
                resource.unlink()
                directory.rmdir()

    def test_missing_rule_and_test_links_are_reported(self):
        for folder in ("rules", "tests", "evals", "examples"):
            with self.subTest(folder=folder):
                self.save(f"Read [{folder}]({folder}/absent.txt) when checking it.")
                self.assertTrue(self.report()["warnings"])

    def test_parenthetical_prose_is_not_a_missing_link(self):
        self.save("Apply the policy (see rules/ only when it is bundled).")
        self.assertEqual(self.report(), {"errors": [], "warnings": []})

    def test_names_are_not_silently_trimmed(self):
        self.assertTrue(validator.check_name(" example-skill ", "example-skill"))

    def test_invalid_manifest_is_a_validation_error(self):
        for content in ("[]", "{broken"):
            with self.subTest(content=content):
                (self.skill / "metadata.json").write_text(content, encoding="utf-8")
                self.assertTrue(self.report()["errors"])

    def run_script(self, name, *args):
        return subprocess.run([sys.executable, "-B", str(SCRIPTS / name), str(self.skill), *args],
                              capture_output=True, text=True, encoding="utf-8", timeout=30)

    def test_unknown_flags_are_usage_errors(self):
        for name in ("validate_skill.py", "package_skill.py"):
            with self.subTest(script=name):
                result = self.run_script(name, "--stric")
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("--stric", result.stderr)

    def test_packaging_refuses_secret_files_and_outside_links(self):
        out = Path(self.temp.name) / "out"
        outside = Path(self.temp.name) / "outside.txt"
        outside.write_text("private", encoding="utf-8")
        (self.skill / "scripts").mkdir()

        def refused():
            result = self.run_script("package_skill.py", str(out))
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertFalse(out.exists())
            return result.stderr

        for name in (".env", ".env.local", ".ENV", "server.key", "id_ed25519", ".npmrc"):
            with self.subTest(file=name):
                path = self.skill / "scripts" / name
                path.write_text("x", encoding="utf-8")
                self.assertIn(f"REFUSED 'scripts/{name}' usually holds secrets", refused())
                path.unlink()
        for target, message in ((outside, "leaves the skill"), (Path(self.temp.name), "leaves the skill"),
                                (self.skill / "scripts", "to a folder"), (self.skill / "absent", "missing file")):
            with self.subTest(target=target.name):
                link = self.skill / "link.txt"
                try:
                    link.symlink_to(target)
                except OSError:
                    self.skipTest("symbolic links aren't available")
                self.assertIn(message, refused())
                link.unlink()
        link.symlink_to(link.name)
        stderr = refused()
        self.assertIn("REFUSED 'link.txt' is a symbolic link", stderr)
        self.assertNotIn("Traceback", stderr)

    @unittest.skipUnless(INCLUDE_PACKAGING, "requires separate packaging authorization")
    def test_first_and_repeat_packages_exclude_generated_archives(self):
        artifact = self.skill / "example-skill.skill"
        (self.skill / "old.skill").write_bytes(b"previous package")
        (self.skill / ".env.example").write_text("TOKEN=", encoding="utf-8")
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        for attempt in range(2):
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "package_skill.py"), str(self.skill), str(self.skill), "--strict"], capture_output=True, text=True, encoding="utf-8", env=env, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["status"], "packaged")
            with zipfile.ZipFile(artifact) as archive:
                self.assertEqual(set(archive.namelist()), {"example-skill/SKILL.md", "example-skill/metadata.json", "example-skill/.env.example"})
                self.assertEqual(json.loads(archive.read("example-skill/metadata.json")), self.manifest)
            self.assertEqual(report["file_count"], 3)


class ExplicitDependencyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.invocations = {
            "consumer-skill": "model", "needed-skill": "model",
            "leaf-skill": "model", "mentioned-skill": "model", "user-flow": "user",
        }
        self.catalog = {}
        for name, invocation in self.invocations.items():
            directory = self.root / "skills" / name
            directory.mkdir(parents=True)
            settings = ""
            if invocation == "user":
                settings = "disable-model-invocation: true\n"
                (directory / "agents").mkdir()
                (directory / "agents/openai.yaml").write_text(
                    "policy:\n  allow_implicit_invocation: false\n", encoding="utf-8")
            (directory / "SKILL.md").write_text(
                f'---\nname: {name}\ndescription: "Use when checking explicit dependency declarations in this fixture."\n'
                f'{settings}license: MIT\ncompatibility: pi\n'
                f'metadata:\n  title: "Fixture"\n  version: "1.0.0"\n  summary: "Dependency fixture."\n  invocation: {invocation}\n'
                '---\n# Fixture\n\n## Handoffs\n\n- Use `mentioned-skill` as an example, not a dependency declaration.\n',
                encoding="utf-8",
            )
            self.catalog[name] = {"requires": []}
        self.catalog["consumer-skill"]["requires"] = ["needed-skill"]
        self.catalog["needed-skill"]["requires"] = ["leaf-skill"]
        self.save_manifests()

    def save_manifests(self):
        (self.root / "catalog.json").write_text(json.dumps({"skills": self.catalog}), encoding="utf-8")
        for name, block in self.catalog.items():
            directory = self.root / "skills" / name
            manifest = manifests.build_manifest(directory, block, self.invocations)
            (directory / "metadata.json").write_text(json.dumps(manifest), encoding="utf-8")

    def group_skills(self):
        base = self.root / "skills"
        for name in self.invocations:
            group = "specialist" if name == "mentioned-skill" else "core"
            (base / group).mkdir(exist_ok=True)
            (base / name).rename(base / group / name)

    def test_grouped_catalog_and_lint(self):
        self.group_skills()
        start = self.root / "skills/specialist/mentioned-skill/scripts"
        self.assertEqual(validator.repo_root(start), self.root)
        self.assertEqual([p.name for p in validator.skill_dirs(self.root)], sorted(self.invocations))
        self.assertEqual(manifests.load_invocations(self.root), self.invocations)
        self.assertEqual(repo_lint.lint(self.root, None).findings, [])
        catalog = readme.build_skill_catalog("", readme.load_skills(self.root))
        self.assertIn("### Core", catalog)
        self.assertIn("### Specialist", catalog)
        self.assertIn("[user-flow](skills/core/user-flow/) | You |", catalog)
        self.assertIn("[mentioned-skill](skills/specialist/mentioned-skill/) | Model |", catalog)

    def test_duplicate_names_across_groups_are_rejected(self):
        self.group_skills()
        duplicate = self.root / "skills/specialist/leaf-skill"
        duplicate.mkdir()
        (duplicate / "SKILL.md").touch()
        with self.assertRaisesRegex(ValueError, "duplicate skill names.*leaf-skill"):
            validator.skill_dirs(self.root)
        findings = repo_lint.lint(self.root, None).findings
        self.assertEqual([f["check"] for f in findings], ["skill-layout"])

    def test_core_cannot_require_a_specialist_even_when_manifests_match(self):
        self.catalog["needed-skill"]["requires"] = ["mentioned-skill"]
        self.save_manifests()
        self.group_skills()
        findings = repo_lint.lint(self.root, {"dependency-manifest"}).findings
        self.assertEqual([f["skill"] for f in findings], ["needed-skill"])
        self.assertIn("core skills may only require core skills", findings[0]["message"])
        self.assertIn("mentioned-skill", findings[0]["message"])

    def test_explicit_dependencies_do_not_depend_on_handoff_wording(self):
        directory = self.root / "skills" / "consumer-skill"
        result = manifests.build_manifest(directory, self.catalog[directory.name], self.invocations)
        self.assertEqual(result["requires"], ["needed-skill"])
        (directory / "SKILL.md").write_text(
            (directory / "SKILL.md").read_text(encoding="utf-8").replace("Use `mentioned-skill`", "Recommend `user-flow`"),
            encoding="utf-8",
        )
        self.assertEqual(manifests.build_manifest(directory, self.catalog[directory.name], self.invocations)["requires"], ["needed-skill"])

    def test_invalid_missing_or_user_invoked_dependencies_are_rejected(self):
        directory = self.root / "skills" / "consumer-skill"
        for value in (None, "needed-skill", [7], [""], ["missing-skill"], ["user-flow"],
                      ["consumer-skill"], ["needed-skill", "needed-skill"]):
            with self.subTest(requires=value):
                block = {**self.catalog[directory.name], "requires": value}
                with self.assertRaises(ValueError):
                    manifests.build_manifest(directory, block, self.invocations)
        block = dict(self.catalog[directory.name])
        del block["requires"]
        with self.assertRaises(ValueError):
            manifests.build_manifest(directory, block, self.invocations)

    def test_repo_lint_finds_stale_skill_names_in_nested_files(self):
        example = self.root / "skills/consumer-skill/assets/examples/case.md"
        example.parent.mkdir(parents=True)
        example.write_text("Hand off to `needed-skill`.\n", encoding="utf-8")
        self.assertFalse(repo_lint.lint(self.root, {"dangling-skill"}).findings)
        example.write_text("Hand off to `retired-skill`.\n", encoding="utf-8")
        findings = repo_lint.lint(self.root, {"dangling-skill"}).findings
        self.assertEqual([f["file"] for f in findings], ["skills/consumer-skill/assets/examples/case.md"])

    def test_repo_lint_detects_dependency_drift(self):
        self.assertFalse(repo_lint.lint(self.root, {"dependency-manifest"}).findings)
        path = self.root / "skills" / "consumer-skill" / "metadata.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["requires"] = []
        path.write_text(json.dumps(manifest), encoding="utf-8")
        self.assertTrue(repo_lint.lint(self.root, {"dependency-manifest"}).findings)

    def test_external_skill_declaration_matches_references(self):
        path = self.root / "skills/consumer-skill/SKILL.md"
        path.write_text(path.read_text(encoding="utf-8") + "Optional `skill://extra-tool`.\n", encoding="utf-8")
        self.assertTrue(repo_lint.lint(self.root, {"dependency-manifest"}).findings)
        self.catalog["consumer-skill"]["optional"] = ["extra-tool"]
        self.save_manifests()
        self.assertFalse(repo_lint.lint(self.root, {"dependency-manifest"}).findings)


if __name__ == "__main__":
    if "--help" in sys.argv:
        print("Usage: python tests/run-validation.py [--include-packaging]\nPackaging is optional.")
    else:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
