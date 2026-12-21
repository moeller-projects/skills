#!/usr/bin/env python3
"""Resolve one capability against the generated registry and installed manifests.

Read {"capability": "stack.manage", "context": {"forge": "azure-devops"}}
from stdin. Context is a flat string-to-string object. --skills-dir selects an
active installation root (repeatable); the default is this skill's siblings.
No skill is executed, installed, or authorized. Exit 0: resolved; 1: unresolved;
2: invalid input or registry. JSON on stdout; diagnostics on stderr.
"""

import argparse
import json
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
REGISTRY_PATH = SKILL_DIR / "assets" / "routes.json"


def available_skills(registry, roots):
    """Read only registered targets; conflicting installed classes fail closed."""
    available = {}
    for name in registry["skills"]:
        if not isinstance(name, str) or len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            raise ValueError("invalid skill name in assets/routes.json; regenerate the registry")
        found = []
        for root in roots:
            directory = root / name
            if not (directory / "SKILL.md").is_file():
                continue
            try:
                manifest = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                found.append(None)
                continue
            invocation = manifest.get("invocation") if isinstance(manifest, dict) and manifest.get("name") == name else None
            found.append(invocation if invocation in ("model", "user") else None)
        if found:
            available[name] = found[0] if all(value == found[0] for value in found) else None
    return available


def resolve(request, registry, available):
    """Return a selection, never an instruction to execute the selected skill."""
    if not isinstance(request, dict) or set(request) - {"capability", "context"}:
        raise ValueError("request must contain capability and optional context only")
    capability = request.get("capability")
    context = request.get("context", {})
    if not isinstance(capability, str) or not capability.strip():
        raise ValueError("capability must be a nonempty string")
    if not isinstance(context, dict) or not all(isinstance(key, str) and key and isinstance(value, str) and value
                                               for key, value in context.items()):
        raise ValueError("context must be an object with nonempty string keys and values")
    result = {"status": "unavailable", "capability": capability, "skill": None,
              "invocation": None, "action": "none", "missing_context": []}
    rules = registry["capabilities"].get(capability)
    if not rules:
        return {**result, "reason": "Capability is not registered."}
    possible = [rule for rule in rules if all(key not in context or context[key] == value
                for key, value in rule.get("when", {}).items())]
    if not possible:
        return {**result, "reason": "No registered route supports this context."}
    missing = sorted({key for rule in possible for key in rule.get("when", {}) if key not in context})
    if missing:
        shared = set.intersection(*(set(rule.get("when", {})) for rule in possible)) - context.keys()
        return {**result, "status": "needs-context", "missing_context": sorted(shared) or missing[:1],
                "reason": "Inspect this context next; branch-specific facts may be needed afterward."}
    if len(possible) != 1:
        return {**result, "reason": "Registered routes are ambiguous; do not select by order."}
    name = possible[0]["skill"]
    invocation = registry["skills"][name]["invocation"]
    if invocation not in ("model", "user"):
        raise ValueError("invalid invocation in assets/routes.json; regenerate the registry")
    if available.get(name) != invocation:
        return {**result, "reason": f"{name} is not installed with matching identity and invocation, or its installations conflict."}
    return {**result, "status": "resolved", "skill": name, "invocation": invocation,
            "action": "recommend" if invocation == "user" else "return",
            "reason": "Unique registered route with a matching installed manifest; no execution or authorization granted."}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skills-dir", type=Path, action="append", help="active skills directory; repeat for multiple roots")
    args = parser.parse_args()
    try:
        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        if not isinstance(registry, dict) or registry.get("version") != 1:
            raise ValueError("unsupported assets/routes.json version; regenerate the registry")
        request = json.load(sys.stdin)
        result = resolve(request, registry, available_skills(registry, args.skills_dir or [SKILL_DIR.parent]))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"error: {exc}; check the request schema and generated assets/routes.json", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "resolved" else 1


if __name__ == "__main__":
    sys.exit(main())
