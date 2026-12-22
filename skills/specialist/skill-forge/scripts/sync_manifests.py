#!/usr/bin/env python3
"""Generate skill manifests from SKILL.md and catalog.json.

The catalog supplies required model skills and optional external integrations.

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

DEFAULT_COMPATIBILITY = ["chatgpt", "codex", "claude-code", "cursor", "opencode", "pi"]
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


def optional_skills(name: str, block: dict, invocations: dict) -> list[str]:
    names = block.get("optional", [])
    if not isinstance(names, list) or not all(
        isinstance(item, str) and TOKEN_RE.fullmatch(item) and item not in invocations for item in names
    ) or len(set(names)) != len(names):
        raise ValueError(f"{name}: optional must list unique external skill names")
    return sorted(names)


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
    optional = optional_skills(skill_dir.name, catalog_block, invocations)
    if optional:
        manifest["optional"] = optional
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
