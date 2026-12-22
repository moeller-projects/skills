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
from unittest.mock import patch

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_DIR / "scripts"
spec = importlib.util.spec_from_file_location("forge_validator", SCRIPTS / "validate_skill.py")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)
manifest_spec = importlib.util.spec_from_file_location("forge_manifests", SCRIPTS / "sync_manifests.py")
manifests = importlib.util.module_from_spec(manifest_spec)
manifest_spec.loader.exec_module(manifests)
INSTALLER_PATH = SKILL_DIR.parents[1] / "scripts" / "install.py"
installer = None
if INSTALLER_PATH.is_file():
    installer_spec = importlib.util.spec_from_file_location("skill_installer", INSTALLER_PATH)
    installer = importlib.util.module_from_spec(installer_spec)
    installer_spec.loader.exec_module(installer)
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
        for folder in ("rules", "tests", "evals"):
            (self.skill / folder).mkdir()
            (self.skill / folder / "resource.txt").write_text("resource", encoding="utf-8")
        self.save("\n".join(f"- `{folder}/resource.txt` — read when checking {folder}." for folder in ("rules", "tests", "evals")))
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
        for folder in ("rules", "tests", "evals"):
            with self.subTest(folder=folder):
                directory = self.skill / folder
                directory.mkdir()
                resource = directory / "resource.txt"
                resource.write_text("resource", encoding="utf-8")
                self.assertTrue(self.report()["warnings"])
                resource.unlink()
                directory.rmdir()

    def test_missing_rule_and_test_links_are_reported(self):
        for folder in ("rules", "tests", "evals"):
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

    @unittest.skipUnless(INCLUDE_PACKAGING, "requires separate packaging authorization")
    def test_first_and_repeat_packages_exclude_generated_archives(self):
        artifact = self.skill / "example-skill.skill"
        (self.skill / "old.skill").write_bytes(b"previous package")
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        for attempt in range(2):
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "package_skill.py"), str(self.skill), str(self.skill), "--strict"], capture_output=True, text=True, encoding="utf-8", env=env, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["status"], "packaged")
            with zipfile.ZipFile(artifact) as archive:
                self.assertEqual(set(archive.namelist()), {"example-skill/SKILL.md", "example-skill/metadata.json"})
                self.assertEqual(json.loads(archive.read("example-skill/metadata.json")), self.manifest)
            self.assertEqual(report["file_count"], 2)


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
            (directory / "SKILL.md").write_text(
                f'---\nname: {name}\ndescription: "Use when checking explicit dependency declarations in this fixture."\n'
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

    @unittest.skipIf(installer is None, "repository installer is not bundled with a standalone skill")
    def test_install_closure_uses_generated_transitive_dependencies(self):
        skills = installer.load_skills(self.root)
        self.assertEqual(installer.closure(["consumer-skill"], skills),
                         ["consumer-skill", "leaf-skill", "needed-skill"])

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

    def install(self, destination, *args, expected=0):
        report = self.install_report(destination, *args, expected=expected)
        return {r["skill"]: r["status"] for r in report["results"]}

    def install_report(self, destination, *args, expected=0):
        proc = subprocess.run([sys.executable, "-B", str(INSTALLER_PATH), "--root", str(self.root),
                               "--dest", str(destination), "--json", *args],
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, expected, proc.stderr)
        return json.loads(proc.stdout)

    @unittest.skipIf(installer is None, "installer not bundled")
    def test_upgrade_all_is_previewable_and_reports_retired_skills(self):
        dest = self.root / "installed"
        source = self.root / "skills/user-flow"
        (source / "old.md").write_text("obsolete")
        self.install(dest, "--harness", "pi", "--apply")
        retired = dest / "workflow-authorization"
        retired.mkdir()
        (retired / "SKILL.md").write_text("preserve")
        (dest / "unrelated").mkdir()
        (source / "old.md").unlink()
        (source / "new.md").write_text("new")
        args = ("--upgrade", "--harness", "codex")
        preview = self.install_report(dest, *args)
        self.assertIn("AGENTS.md", preview["reminder"])
        self.assertEqual(preview["retired"], ["workflow-authorization"])
        self.assertTrue((dest / "user-flow/old.md").exists())
        self.assertFalse((dest / "user-flow/new.md").exists())
        self.assertEqual(self.install(dest, *args, "--apply")["user-flow"], "written")
        self.assertEqual(self.install_report(dest, "--upgrade")["harness"], "codex")
        self.assertEqual((retired / "SKILL.md").read_text(), "preserve")
        self.assertFalse((dest / "user-flow/old.md").exists())
        self.assertTrue((dest / "user-flow/agents/openai.yaml").exists())
        self.assertNotIn("disable-model-invocation", (dest / "user-flow/SKILL.md").read_text())
        self.assertEqual((dest / "user-flow/new.md").read_text(), "new")
        self.assertEqual(set(self.install(dest, *args, "--apply").values()), {"unchanged"})

    @unittest.skipIf(installer is None, "installer not bundled")
    def test_identical_untracked_copy_gets_file_hashes_on_apply_only(self):
        dest = self.root / "installed"
        args = ("--skill", "user-flow", "--harness", "pi")
        self.install(dest, *args, "--apply")
        flow = dest / "user-flow"
        receipt = flow / installer.RECEIPT
        receipt.unlink()
        self.assertEqual(self.install(dest, *args), {"user-flow": "would-track"})
        self.assertFalse(receipt.exists())
        self.assertEqual(self.install(dest, *args, "--apply"), {"user-flow": "tracked"})
        self.assertEqual(installer.read_receipt(flow)["files"], installer.hashes(installer.installed_files(flow)))
        self.assertEqual(self.install(dest, "--upgrade", "--skill", "user-flow"), {"user-flow": "unchanged"})

    @unittest.skipIf(installer is None, "installer not bundled")
    def test_legacy_upgrade_checks_the_whole_release_before_adoption(self):
        skill = self.root / "installed" / "user-flow"
        skill.mkdir(parents=True)
        old = {Path("SKILL.md"): b"---\nname: user-flow\n---\nold\n", Path("rules.md"): b"previous\n"}
        release = {"fixture": {skill.name: [installer.legacy_digest(old)]}}
        (self.root / "legacy-installs.json").write_text(json.dumps(release), encoding="utf-8")
        for path, data in old.items():
            (skill / path).write_bytes(data.replace(b"\n", b"\r\n"))
        with patch.object(installer, "SCRIPT_DIR", self.root):
            current = installer.installed_files(skill)
            self.assertEqual(installer.upgrade_conflicts(skill.name, skill, current), [])
            for path in old:
                edited = {**current, path: b"my edits"}
                self.assertTrue(installer.upgrade_conflicts(skill.name, skill, edited))
            self.assertTrue(installer.upgrade_conflicts(skill.name, skill, {Path("SKILL.md"): old[Path("SKILL.md")]}))

    @unittest.skipIf(installer is None, "installer not bundled")
    def test_upgrade_detects_edits_deletions_additions_and_unknown_copies(self):
        for case in ("edit", "delete", "extra", "untracked", "bad-receipt"):
            with self.subTest(case=case):
                dest = self.root / case
                args = ("--skill", "consumer-skill")
                self.install(dest, *args, "--apply")
                source = self.root / "skills/consumer-skill/SKILL.md"
                source.write_text(source.read_text() + "\nrevision")
                leaf = dest / "leaf-skill"
                doc = leaf / "SKILL.md"
                if case == "delete":
                    doc.unlink()
                elif case == "extra":
                    (leaf / "mine.txt").write_text("local")
                else:
                    doc.write_text("local")
                if case == "untracked":
                    (leaf / installer.RECEIPT).unlink()
                if case == "bad-receipt":
                    (leaf / installer.RECEIPT).write_text("{")
                def snapshot():
                    return {p: p.read_bytes() for p in dest.rglob("*") if p.is_file()}
                before = snapshot()
                result = self.install(dest, *args, "--upgrade", "--apply", expected=1)
                self.assertIn(result["leaf-skill"], {"error", "conflict"})
                self.assertEqual(result["consumer-skill"], "blocked")
                self.assertEqual(before, snapshot())

    @unittest.skipIf(installer is None, "installer not bundled")
    def test_second_install_and_force_preserve_shared_dependency(self):
        dest = self.root / "installed"
        self.catalog["user-flow"]["requires"] = ["needed-skill"]
        self.save_manifests()
        self.install(dest, "--skill", "user-flow", "--apply")
        result = self.install(dest, "--skill", "consumer-skill", "--apply")
        self.assertEqual(result, {"needed-skill": "unchanged", "leaf-skill": "unchanged",
                                  "consumer-skill": "written"})
        local = dest / "leaf-skill" / "SKILL.md"
        local.write_text("local edits", encoding="utf-8")
        target = dest / "consumer-skill" / "SKILL.md"
        target.write_text("old", encoding="utf-8")
        result = self.install(dest, "--skill", "consumer-skill", "--apply", "--force", expected=1)
        self.assertEqual(result["leaf-skill"], "conflict")
        self.assertEqual(result["consumer-skill"], "blocked")
        self.assertEqual(local.read_text(encoding="utf-8"), "local edits")
        self.assertEqual(target.read_text(encoding="utf-8"), "old")
        self.assertNotIn("written", result.values())

    @unittest.skipIf(installer is None, "installer not bundled")
    def test_harness_overlays_are_user_only(self):
        for harness in installer.HARNESSES:
            with self.subTest(harness=harness):
                dest = self.root / harness
                args = ["--harness", harness, "--skill", "user-flow", "--skill", "consumer-skill"]
                self.install(dest, *args)
                self.assertFalse(dest.exists())
                self.install(dest, *args, "--apply")
                self.assertEqual(set(self.install(dest, *args, "--apply").values()), {"unchanged"})
                for name in ("user-flow", "consumer-skill", "leaf-skill"):
                    text = (dest / name / "SKILL.md").read_text(encoding="utf-8")
                    self.assertEqual("disable-model-invocation: true" in text,
                                     name == "user-flow" and harness in ("pi", "claude-code"))
                    policy = dest / name / "agents/openai.yaml"
                    self.assertEqual(policy.exists(), name == "user-flow" and harness == "codex")
                    if policy.exists():
                        self.assertEqual(policy.read_text(encoding="utf-8"), "policy:\n  allow_implicit_invocation: false\n")

    @unittest.skipIf(installer is None, "repository installer is not bundled with a standalone skill")
    def test_reinstall_replaces_stale_pi_user_invocation_overlay(self):
        destination = self.root / "installed"
        target = destination / "consumer-skill"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("---\ndisable-model-invocation: true\n---\nold", encoding="utf-8")
        installer.copy_skill("consumer-skill", installer.load_skills(self.root), destination, "pi", True)
        self.assertNotIn("disable-model-invocation", (target / "SKILL.md").read_text(encoding="utf-8"))
        user_text = (self.root / "skills" / "user-flow" / "SKILL.md").read_text(encoding="utf-8")
        overlaid = installer.overlay(user_text, "pi", "user")
        self.assertEqual(overlaid.count("disable-model-invocation: true"), 1)
        self.assertEqual(installer.overlay(overlaid, "pi", "user"), overlaid)


if __name__ == "__main__":
    if "--help" in sys.argv:
        print("Usage: python tests/run-validation.py [--include-packaging]\nPackaging is optional.")
    else:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
