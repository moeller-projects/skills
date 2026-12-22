#!/usr/bin/env python3
"""Install named skills and required model skills. Dry-run unless --apply is given.

Use --harness pi, claude-code or codex to restrict user workflows to explicit
invocation. Generic installs preserve portable frontmatter. Existing identical
skills are skipped. Name a changed skill explicitly with --force to refresh it.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = SCRIPT_DIR.parent
SKIP_DIRS = {"__pycache__", ".git", ".baseline"}
SKIP_SUFFIXES = {".skill", ".pyc"}
HARNESSES = ("generic", "pi", "claude-code", "codex")
USER_INVOKED_FIELD = "disable-model-invocation: true"


def load_skills(root: Path) -> dict:
    skills = {}
    for skill_dir in sorted(p for p in (root / "skills").iterdir() if p.is_dir()):
        manifest_path = skill_dir / "metadata.json"
        if not manifest_path.is_file():
            raise SystemExit(f"error: missing {manifest_path}; run sync_manifests.py first")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        requires = manifest.get("requires", [])
        if not isinstance(requires, list):
            raise SystemExit(f"error: {manifest_path} requires must be a list")
        skills[skill_dir.name] = {
            "dir": skill_dir,
            "invocation": manifest.get("invocation", "model"),
            "requires": requires,
        }
    return skills


def closure(names: list[str], skills: dict) -> list[str]:
    ordered, seen = [], set()
    stack = list(names)
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        if name not in skills:
            raise SystemExit(f"error: unknown skill '{name}'")
        seen.add(name)
        ordered.append(name)
        stack.extend(skills[name]["requires"])
    return sorted(ordered)


def overlay(text: str, harness: str, invocation: str) -> str:
    if harness not in ("pi", "claude-code") or invocation != "user":
        return text
    lines = text.splitlines(keepends=True)
    if lines and lines[0].strip() == "---" and USER_INVOKED_FIELD not in text.split("---", 2)[1]:
        lines.insert(1, USER_INVOKED_FIELD + "\n")
    return "".join(lines)


def files(directory: Path):
    for path in sorted(directory.rglob("*")):
        relative = path.relative_to(directory)
        if SKIP_DIRS.intersection(relative.parts) or path.suffix in SKIP_SUFFIXES:
            continue
        if path.is_symlink():
            raise ValueError(f"refusing linked file: {path}")
        if path.is_file():
            yield relative, path


def desired_files(skill: dict, harness: str) -> dict:
    result = {}
    for relative, path in files(skill["dir"]):
        if relative == Path("SKILL.md"):
            text = overlay(path.read_text(encoding="utf-8"), harness, skill["invocation"])
            result[relative] = text.encode("utf-8")
        else:
            result[relative] = path.read_bytes()
    if harness == "codex" and skill["invocation"] == "user":
        policy = Path("agents/openai.yaml")
        if policy in result:
            raise ValueError("cannot overwrite a bundled agents/openai.yaml policy")
        result[policy] = b"policy:\n  allow_implicit_invocation: false\n"
    return result


def copy_skill(name: str, skills: dict, dest: Path, harness: str, force: bool) -> None:
    source = skills[name]["dir"].resolve()
    target = dest.resolve() / name
    if target.is_symlink() or target.resolve() != target or target in (source, *source.parents) or source in target.parents:
        raise ValueError(f"unsafe installation target: {target}")
    desired = desired_files(skills[name], harness)
    if target.exists():
        if not force:
            raise FileExistsError(target)
        shutil.rmtree(target)
    for relative, content in desired.items():
        path = target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        if (source / relative).is_file():
            shutil.copymode(source / relative, path)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--dest", type=Path, required=True,
                        help="destination skills directory")
    parser.add_argument("--skill", action="append", default=None,
                        help="skill to install (repeatable; default: all)")
    parser.add_argument("--harness", choices=HARNESSES, default="generic")
    parser.add_argument("--apply", action="store_true",
                        help="write the files (default: dry run)")
    parser.add_argument("--force", action="store_true",
                        help="refresh only explicitly named skills")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    root = args.root.resolve()
    if not (root / "skills").is_dir():
        print(f"error: no skills/ directory under {root}", file=sys.stderr)
        return 2
    skills = load_skills(root)
    requested = args.skill or sorted(skills)
    names = closure(requested, skills)

    if args.force and not args.skill:
        parser.error("--force requires at least one explicit --skill")
    dest = args.dest.resolve()
    if dest == root / "skills" or root / "skills" in dest.parents:
        parser.error("destination must be outside the source skills directory")
    results = []
    failed = False
    for name in names:
        target = dest / name
        skill = skills[name]
        status = "would-write"
        try:
            if target.is_symlink() or target.resolve() != target:
                raise ValueError(f"refusing linked destination: {target}")
            desired = desired_files(skill, args.harness)
            if target.exists():
                if not target.is_dir():
                    raise ValueError(f"expected a skill directory: {target}")
                if {rel: path.read_bytes() for rel, path in files(target)} == desired:
                    status = "unchanged"
                elif not (args.force and name in requested):
                    status = "conflict"
                    failed = True
                    print(f"{target} differs. Review edits before naming --skill {name} --force.", file=sys.stderr)
        except (OSError, ValueError) as exc:
            print(exc, file=sys.stderr)
            failed = True
            status = "error"
        results.append({"skill": name, "invocation": skill["invocation"],
                        "target": str(target), "status": status})

    if args.apply:
        for row in results:
            if row["status"] != "would-write":
                continue
            if failed:
                row["status"] = "blocked"
                continue
            name = row["skill"]
            try:
                copy_skill(name, skills, dest, args.harness, args.force and name in requested)
                row["status"] = "written"
            except (OSError, ValueError) as exc:
                print(exc, file=sys.stderr)
                row["status"] = "error"
                failed = True
    if args.json:
        print(json.dumps({"apply": args.apply, "harness": args.harness,
                          "dest": str(dest), "results": results}, indent=2))
    else:
        print(f"Destination {dest} ({args.harness})")
        for row in results:
            print(f"  {row['status']:>11}  {row['skill']} ({row['invocation']}-invoked)")
        if not args.apply:
            print("dry run; pass --apply to write")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
