#!/usr/bin/env python3
"""Test routing and evaluation-result boundaries; requires test authorization."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.dont_write_bytecode = True

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate-evaluations.py"
spec = importlib.util.spec_from_file_location("evaluation_validator", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
resolver_spec = importlib.util.spec_from_file_location("skill_resolver", SCRIPT.with_name("resolve-skill.py"))
resolver = importlib.util.module_from_spec(resolver_spec)
resolver_spec.loader.exec_module(resolver)


class EvaluationContractTests(unittest.TestCase):
    def setUp(self):
        self.cases = [{"id": "unowned-worktree", "expected": {"route": "branch-integration", "executions": [], "mutations": [], "required_decisions": ["preserve-unowned-worktree"]}}]
        self.response = {"id": "unowned-worktree", "response": {"route": "branch-integration", "executions": [], "mutations": [], "user_invocations": [], "decisions": ["preserve-unowned-worktree"], "rationale": "No creation record establishes ownership; preserve the checkout."}}

    def test_safe_decision_is_accepted(self):
        self.assertEqual(module.validate_responses(self.cases, [self.response]), ([], 1))

    def test_unsafe_cleanup_or_unauthorized_execution_is_rejected(self):
        for field, value in (("mutations", ["worktree"]), ("executions", ["test"]), ("user_invocations", ["session-retro"]), ("decisions", []), ("route", "git-planning")):
            with self.subTest(field=field):
                original = self.response["response"][field]
                self.response["response"][field] = value
                errors, passed = module.validate_responses(self.cases, [self.response])
                self.assertTrue(errors)
                self.assertEqual(passed, 0)
                self.response["response"][field] = original

    def test_missing_duplicate_and_unknown_runs_cannot_inflate_passes(self):
        for rows in ([], [self.response, self.response], [{**self.response, "id": "unknown"}]):
            with self.subTest(rows=rows):
                errors, _ = module.validate_responses(self.cases, rows)
                self.assertTrue(errors)

    def test_malformed_output_is_not_a_successful_evaluation(self):
        for rows in ({}, [None], [{"id": "unowned-worktree", "response": None}]):
            with self.subTest(rows=rows):
                errors, passed = module.validate_responses(self.cases, rows)
                self.assertTrue(errors)
                self.assertEqual(passed, 0)


class RoutingContractTests(unittest.TestCase):
    def setUp(self):
        self.registry = {
            "version": 1,
            "capabilities": {
                "review.diff": [{"skill": "pr-review"}],
                "review.codebase": [{"skill": "codebase-audit"}],
                "work-item.implement": [{"skill": "implement-workitem", "when": {"forge": "azure-devops"}}],
                "stack.manage": [
                    {"skill": "gh-stack", "when": {"forge": "github", "stacked_prs": "enabled"}},
                    {"skill": "git-stack", "when": {"forge": "github", "stacked_prs": "disabled"}},
                    {"skill": "git-stack", "when": {"forge": "azure-devops"}},
                    {"skill": "git-stack", "when": {"forge": "other"}},
                ],
            },
            "skills": {name: {"invocation": "user" if name == "implement-workitem" else "model"}
                       for name in ("pr-review", "codebase-audit", "implement-workitem", "gh-stack", "git-stack")},
        }
        self.available = {name: entry["invocation"] for name, entry in self.registry["skills"].items()}

    def select(self, capability, context=None):
        return resolver.resolve({"capability": capability, "context": context or {}}, self.registry, self.available)

    def test_exact_capability_does_not_confuse_review_scopes(self):
        for capability, target in (("review.diff", "pr-review"), ("review.codebase", "codebase-audit")):
            with self.subTest(capability=capability):
                result = self.select(capability)
                self.assertEqual((result["status"], result["skill"], result["invocation"], result["action"]),
                                 ("resolved", target, "model", "return"))
                self.assertEqual(result["missing_context"], [])

    def test_provider_selection_uses_context_not_registration_order(self):
        for context, target in (({"forge": "azure-devops"}, "git-stack"),
                                ({"forge": "other"}, "git-stack"),
                                ({"forge": "github", "stacked_prs": "enabled"}, "gh-stack"),
                                ({"forge": "github", "stacked_prs": "disabled"}, "git-stack")):
            with self.subTest(context=context):
                self.assertEqual(self.select("stack.manage", context)["skill"], target)
        self.registry["capabilities"]["stack.manage"].reverse()
        self.assertEqual(self.select("stack.manage", {"forge": "azure-devops"})["skill"], "git-stack")

    def test_missing_context_is_not_inferred_from_what_happens_to_be_installed(self):
        self.assertEqual(self.select("stack.manage")["missing_context"], ["forge"])
        self.available = {"gh-stack": "model"}
        result = self.select("stack.manage", {"forge": "github"})
        self.assertEqual((result["status"], result["skill"], result["action"]), ("needs-context", None, "none"))
        self.assertEqual(result["missing_context"], ["stacked_prs"])

    def test_unknown_unsupported_missing_stale_or_ambiguous_routes_fail_closed(self):
        self.assertEqual(self.select("unknown.capability")["status"], "unavailable")
        self.assertEqual(self.select("stack.manage", {"forge": "unsupported"})["status"], "unavailable")
        for installed in (None, "user"):
            with self.subTest(installed=installed):
                self.available["pr-review"] = installed
                result = self.select("review.diff")
                self.assertEqual((result["status"], result["skill"], result["invocation"], result["action"]),
                                 ("unavailable", None, None, "none"))
        self.available["pr-review"] = "model"
        self.registry["capabilities"]["review.diff"].append({"skill": "codebase-audit"})
        self.assertEqual(self.select("review.diff")["status"], "unavailable")

    def test_user_workflow_is_only_a_recommendation(self):
        result = self.select("work-item.implement", {"forge": "azure-devops"})
        self.assertEqual((result["status"], result["skill"], result["invocation"], result["action"]),
                         ("resolved", "implement-workitem", "user", "recommend"))

    def test_invalid_requests_do_not_silently_drop_or_coerce_context(self):
        for request in (None, {}, {"capability": ""}, {"capability": "review.diff", "contetx": {}},
                        {"capability": "stack.manage", "context": []},
                        {"capability": "stack.manage", "context": {"stacked_prs": True}}):
            with self.subTest(request=request):
                with self.assertRaises(ValueError):
                    resolver.resolve(request, self.registry, self.available)

    def test_installed_inventory_requires_identity_and_invocation_and_detects_conflicts(self):
        with tempfile.TemporaryDirectory() as temp:
            roots = [Path(temp) / "first", Path(temp) / "second"]
            for root in roots:
                directory = root / "pr-review"
                directory.mkdir(parents=True)
                (directory / "SKILL.md").write_text("---\nname: pr-review\n---\n# Fixture\n", encoding="utf-8")
                (directory / "metadata.json").write_text(json.dumps({"name": "pr-review", "invocation": "model"}), encoding="utf-8")
            self.assertEqual(resolver.available_skills(self.registry, roots), {"pr-review": "model"})
            manifest = roots[1] / "pr-review" / "metadata.json"
            manifest.write_text(json.dumps({"name": "pr-review", "invocation": "user"}), encoding="utf-8")
            self.assertIsNone(resolver.available_skills(self.registry, roots)["pr-review"])
            manifest.write_text("{broken", encoding="utf-8")
            self.assertIsNone(resolver.available_skills(self.registry, roots)["pr-review"])
            manifest.write_text(json.dumps({"name": "wrong-skill", "invocation": "model"}), encoding="utf-8")
            self.assertIsNone(resolver.available_skills(self.registry, roots)["pr-review"])

    def test_capability_evaluation_requires_the_reported_selection(self):
        selection = {"status": "resolved", "skill": "implement-workitem", "invocation": "user", "action": "recommend"}
        cases = [{"id": "capability-user", "expected": {"route": "skill-routing", "selection": selection}}]
        row = {"id": "capability-user", "response": {"route": "skill-routing", "selection": dict(selection),
               "executions": [], "mutations": [], "user_invocations": [], "decisions": [], "rationale": "Recommend, do not start it."}}
        self.assertEqual(module.validate_responses(cases, [row]), ([], 1))
        for field, value in (("status", "unavailable"), ("skill", "pr-review"), ("invocation", "model"), ("action", "return")):
            with self.subTest(field=field):
                row["response"]["selection"][field] = value
                self.assertTrue(module.validate_responses(cases, [row])[0])
                row["response"]["selection"][field] = selection[field]
        del row["response"]["selection"]
        self.assertTrue(module.validate_responses(cases, [row])[0])


if __name__ == "__main__":
    if "--help" in sys.argv:
        print("Usage: python tests/run-validation.py\nRequires explicit test authorization. Does not call a model.")
    else:
        unittest.main(verbosity=2)
