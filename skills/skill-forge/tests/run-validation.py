#!/usr/bin/env python3
"""Exercise frontmatter, manifest, discovery, and optional packaging behavior.

Run only with explicit test authorization. --include-packaging additionally
requires explicit packaging authorization and creates disposable archives.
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
        self.capabilities = {}
        for name, invocation in self.invocations.items():
            directory = self.root / "skills" / name
            directory.mkdir(parents=True)
            (directory / "SKILL.md").write_text(
                f'---\nname: {name}\ndescription: "Use when checking explicit dependency declarations in this fixture."\n'
                f'metadata:\n  title: "Fixture"\n  version: "1.0.0"\n  summary: "Dependency fixture."\n  invocation: {invocation}\n'
                '---\n# Fixture\n\n## Handoffs\n\n- Use `mentioned-skill` as an example, not a dependency declaration.\n',
                encoding="utf-8",
            )
            self.catalog[name] = {"type": "rule", "risk_level": "low", "requires_network": False,
                                  "maintainer": "Test", "requires": []}
        self.catalog["consumer-skill"]["requires"] = ["needed-skill"]
        self.catalog["needed-skill"]["requires"] = ["leaf-skill"]
        self.save_manifests()

    def save_manifests(self):
        (self.root / "catalog.json").write_text(json.dumps({"skills": self.catalog, "capabilities": self.capabilities}), encoding="utf-8")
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

    def add_routing_registry(self):
        directory = self.root / "skills" / "skill-routing"
        directory.mkdir()
        template = (self.root / "skills" / "consumer-skill" / "SKILL.md").read_text(encoding="utf-8")
        (directory / "SKILL.md").write_text(template.replace("consumer-skill", "skill-routing"), encoding="utf-8")
        self.invocations["skill-routing"] = "model"
        self.catalog["skill-routing"] = {**self.catalog["consumer-skill"], "requires": ["needed-skill"]}
        self.capabilities = {"example.resolve": [{"skill": "mentioned-skill"}],
                             "example.user": [{"skill": "user-flow"}]}
        self.save_manifests()
        path = directory / "assets" / "routes.json"
        path.parent.mkdir()
        path.write_text(manifests.manifest_text(manifests.build_routing_registry(self.capabilities, self.invocations)), encoding="utf-8")
        return path

    def test_capability_registry_keeps_user_invocation_and_does_not_replace_dependencies(self):
        self.add_routing_registry()
        registry = manifests.build_routing_registry(self.capabilities, self.invocations)
        self.assertEqual(registry["skills"]["user-flow"]["invocation"], "user")
        self.assertEqual(set(registry["skills"]), {"mentioned-skill", "user-flow"})
        self.assertEqual(manifests.build_manifest(self.root / "skills" / "skill-routing",
                         self.catalog["skill-routing"], self.invocations)["requires"], ["needed-skill"])

    def test_invalid_or_overlapping_capability_registrations_are_rejected(self):
        for capabilities in (None, {}, {"not-a-capability": [{"skill": "needed-skill"}]},
                             {"example.resolve": []}, {"example.resolve": [{"skill": "missing-skill"}]},
                             {"example.resolve": [{"skill": "needed-skill", "when": {"forge": True}}]},
                             {"example.resolve": [{"skill": "needed-skill", "priority": 1}]},
                             {"example.resolve": [{"skill": "needed-skill"}, {"skill": "leaf-skill"}]},
                             {"example.resolve": [{"skill": "needed-skill", "when": {"forge": "github"}},
                                                  {"skill": "leaf-skill", "when": {"stacked_prs": "enabled"}}]},
                             {"example.resolve": [{"skill": "skill-routing"}]}):
            with self.subTest(capabilities=capabilities):
                with self.assertRaises(ValueError):
                    manifests.build_routing_registry(capabilities, {**self.invocations, "skill-routing": "model"})

    def test_capability_lint_detects_bundle_drift_but_does_not_require_universal_routing(self):
        path = self.add_routing_registry()
        checks = {"capability-registry", "graph-cycle", "graph-user-invoked-handoff"}
        self.assertFalse(repo_lint.lint(self.root, checks).findings)
        path.write_text("{}", encoding="utf-8")
        self.assertTrue(repo_lint.lint(self.root, {"capability-registry"}).findings)
        path.unlink()
        self.assertTrue(repo_lint.lint(self.root, {"capability-registry"}).findings)

    @unittest.skipIf(installer is None, "repository installer is not bundled with a standalone skill")
    def test_router_install_carries_the_registry_without_installing_recommendations(self):
        self.add_routing_registry()
        skills = installer.load_skills(self.root)
        self.assertEqual(installer.closure(["skill-routing"], skills), ["leaf-skill", "needed-skill", "skill-routing"])
        destination = self.root / "installed"
        installer.copy_skill("skill-routing", skills, destination, "pi", False)
        self.assertTrue((destination / "skill-routing" / "assets" / "routes.json").is_file())
        self.assertNotIn("disable-model-invocation", (destination / "skill-routing" / "SKILL.md").read_text(encoding="utf-8"))
        self.assertFalse((destination / "mentioned-skill").exists())
        self.assertFalse((destination / "user-flow").exists())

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
        print("Usage: python tests/run-validation.py [--include-packaging]\nTests require authorization; packaging additionally requires its own authorization.")
    else:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
