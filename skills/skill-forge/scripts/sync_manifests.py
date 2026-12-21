#!/usr/bin/env python3
"""Generate manifests and the bundled routing registry from canonical sources.

SKILL.md frontmatter is canonical for ``name``, ``title``, ``version``,
``summary``, ``invocation``, ``compatibility``, and ``allowed-tools``.
``catalog.json`` at the repository root supplies the catalog-only block:
``type``, ``risk_level``, ``requires_network``, ``maintainer``, and an explicit
``requires`` list of composed model-invoked primitives. Prose handoffs are not
dependency declarations. Top-level ``capabilities`` compile into
``skills/skill-routing/assets/routes.json`` with each target's invocation class.
Registry candidates are not implicit installation dependencies.

The manifest does not carry ``activation``: ``use_when``/``avoid_when``
restate the description, which already carries the triggering burden. The
manifest ``compatibility`` is the harness list when the frontmatter value is a
plain comma-separated list of tokens, and the default harness list otherwise
(for example, when the frontmatter states a runtime requirement instead).

Usage:
    python skills/skill-forge/scripts/sync_manifests.py [--root PATH]
        [--catalog PATH] [--check] [--json]

Exit codes:
    0  generated files written, or already in sync under --check
    1  --check found drift
    2  usage error / missing catalog or skill
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = SCRIPT_DIR.parents[2]
DEFAULT_CATALOG = DEFAULT_ROOT / "catalog.json"

sys.path.insert(0, str(SCRIPT_DIR))
import validate_skill  # noqa: E402  (same directory)

DEFAULT_COMPATIBILITY = ["chatgpt", "codex", "claude-code", "cursor", "opencode"]
CATALOG_FIELDS = ("type", "risk_level", "requires_network", "maintainer")
TOKEN_RE = re.compile(r"^[a-z][a-z0-9-]*$")


def load_invocations(root: Path) -> dict[str, str]:
    """Map each skill name to its invocation class (default model)."""
    invocations = {}
    for skill_dir in sorted(p for p in (root / "skills").iterdir() if p.is_dir()):
        frontmatter, _ = validate_skill.parse_frontmatter(
            (skill_dir / "SKILL.md").read_text(encoding="utf-8"))
        extra = frontmatter.get("metadata")
        extra = extra if isinstance(extra, dict) else {}
        invocations[skill_dir.name] = extra.get("invocation", "model")
    return invocations


def declared_requires(name: str, catalog_block: dict,
                      invocations: dict[str, str]) -> list[str]:
    """Validate the catalog's explicit composition contract, independent of prose."""
    required = catalog_block.get("requires")
    if not isinstance(required, list) or not all(
        isinstance(dependency, str) and dependency for dependency in required
    ):
        raise ValueError(f"{name}: catalog requires must be an explicit string array (use [] for none)")
    if len(set(required)) != len(required):
        raise ValueError(f"{name}: catalog requires contains duplicate dependencies")
    for dependency in required:
        if dependency == name:
            raise ValueError(f"{name}: a skill cannot require itself")
        if dependency not in invocations:
            raise ValueError(f"{name}: unknown required skill '{dependency}'")
        if invocations[dependency] != "model":
            raise ValueError(f"{name}: required skill '{dependency}' must be model-invoked")
    return sorted(required)


def build_routing_registry(capabilities: object, invocations: dict[str, str]) -> dict:
    """Compile optional providers; reject overlapping rules rather than rank them."""
    if not isinstance(capabilities, dict) or not capabilities:
        raise ValueError("catalog capabilities must be a nonempty object")
    compiled = {}
    targets = set()
    for capability, rules in sorted(capabilities.items()):
        if not isinstance(capability, str) or not re.fullmatch(r"[a-z][a-z0-9-]*(?:\.[a-z][a-z0-9-]*)+", capability):
            raise ValueError("capability identifiers must be dot-separated lowercase task names")
        if not isinstance(rules, list) or not rules:
            raise ValueError(f"{capability}: routes must be a nonempty array")
        compiled[capability] = []
        for rule in rules:
            if not isinstance(rule, dict) or set(rule) - {"skill", "when"}:
                raise ValueError(f"{capability}: each route accepts skill and optional when only")
            target = rule.get("skill")
            if not isinstance(target, str) or target not in invocations:
                raise ValueError(f"{capability}: unknown skill {target!r}")
            if target == "skill-routing":
                raise ValueError(f"{capability}: the resolver must not route to itself")
            if invocations[target] not in ("model", "user"):
                raise ValueError(f"{target}: invocation must be model or user")
            when = rule.get("when", {})
            if not isinstance(when, dict) or not all(isinstance(key, str) and key and isinstance(value, str) and value
                                                   for key, value in when.items()):
                raise ValueError(f"{capability}: when must contain nonempty string keys and values")
            for previous in compiled[capability]:
                prior = previous.get("when", {})
                if all(key not in prior or prior[key] == value for key, value in when.items()):
                    raise ValueError(f"{capability}: overlapping routes must be distinguished by context")
            entry = {"skill": target}
            if when:
                entry["when"] = dict(sorted(when.items()))
            compiled[capability].append(entry)
            targets.add(target)
    return {"version": 1, "capabilities": compiled,
            "skills": {name: {"invocation": invocations[name]} for name in sorted(targets)}}


def compatibility_list(value: object) -> list[str]:
    if isinstance(value, str):
        parts = [part.strip() for part in value.split(",")]
        if parts and all(TOKEN_RE.match(part) for part in parts):
            return parts
    return list(DEFAULT_COMPATIBILITY)


def build_manifest(skill_dir: Path, catalog_block: dict,
                   invocations: dict[str, str]) -> dict:
    frontmatter, _ = validate_skill.parse_frontmatter(
        (skill_dir / "SKILL.md").read_text(encoding="utf-8"))
    extra = frontmatter.get("metadata")
    extra = extra if isinstance(extra, dict) else {}
    invocation = extra.get("invocation", "model")
    if invocation not in ("model", "user"):
        raise ValueError(f"{skill_dir.name}: metadata.invocation must be model or user")
    manifest = {
        "name": frontmatter.get("name", skill_dir.name),
        "title": extra.get("title", ""),
        "version": extra.get("version", ""),
        "summary": extra.get("summary", ""),
        "invocation": invocation,
        "compatibility": compatibility_list(frontmatter.get("compatibility")),
    }
    tools = frontmatter.get("allowed-tools")
    if isinstance(tools, str) and tools.split():
        manifest["allowed_tools"] = tools.split()
    manifest["requires"] = declared_requires(skill_dir.name, catalog_block, invocations)
    for field in CATALOG_FIELDS:
        manifest[field] = catalog_block[field]
    return manifest


def manifest_text(manifest: dict) -> str:
    return json.dumps(manifest, indent=2) + "\n"


def sync_generated(path: Path, desired: str, check: bool) -> str:
    current = path.read_text(encoding="utf-8") if path.is_file() else ""
    if current.replace("\r\n", "\n") == desired:
        return "in-sync"
    if check:
        return "drift"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(desired)
    return "written"


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    parser.add_argument("--check", action="store_true",
                        help="fail on drift instead of writing manifests")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    root = args.root.resolve()
    if not (root / "skills").is_dir():
        print(f"error: no skills/ directory under {root}", file=sys.stderr)
        return 2
    if not args.catalog.is_file():
        print(f"error: catalog not found: {args.catalog}", file=sys.stderr)
        return 2
    try:
        source = json.loads(args.catalog.read_text(encoding="utf-8"))
        catalog = source.get("skills", {})
        if not isinstance(catalog, dict):
            raise ValueError("catalog skills must be an object")
        invocations = load_invocations(root)
        capabilities = source.get("capabilities", {})
        if not isinstance(capabilities, dict):
            raise ValueError("catalog capabilities must be an object")
        if capabilities and "skill-routing" not in invocations:
            raise ValueError("capability registry requires the skill-routing skill")
        registry = build_routing_registry(capabilities, invocations) if "skill-routing" in invocations else None
    except (OSError, ValueError, AttributeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    skill_dirs = sorted(p for p in (root / "skills").iterdir() if p.is_dir())
    names = {p.name for p in skill_dirs}
    missing = names - set(catalog)
    extra = set(catalog) - names
    if missing or extra:
        print(f"error: catalog mismatch; missing={sorted(missing)} extra={sorted(extra)}",
              file=sys.stderr)
        return 2

    results = []
    for skill_dir in skill_dirs:
        try:
            manifest = build_manifest(skill_dir, catalog[skill_dir.name], invocations)
        except (OSError, ValueError) as exc:
            results.append({"skill": skill_dir.name, "status": "error", "detail": str(exc)})
            continue
        status = sync_generated(skill_dir / "metadata.json", manifest_text(manifest), args.check)
        results.append({"skill": skill_dir.name, "status": status})

    if registry is not None:
        path = root / "skills" / "skill-routing" / "assets" / "routes.json"
        status = sync_generated(path, manifest_text(registry), args.check)
        results.append({"skill": "skill-routing/assets/routes.json", "status": status})

    drifted = [r for r in results if r["status"] in ("drift", "error")]
    if args.json:
        print(json.dumps({"valid": not drifted, "check": args.check,
                          "results": results}, indent=2))
    else:
        for r in results:
            print(f"{r['status']:>8}  {r['skill']}" + (
                f": {r['detail']}" if r.get("detail") else ""))
        print(f"{len(results)} generated file(s); {len(drifted)} need attention")
    return 1 if drifted else 0


if __name__ == "__main__":
    sys.exit(main())
