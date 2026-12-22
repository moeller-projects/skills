#!/usr/bin/env python3
"""Install named skills and required model skills. Dry-run unless --apply is given.

Use --harness pi, claude-code or codex to restrict user workflows to explicit
invocation. Generic installs preserve portable frontmatter. Existing identical
skills are skipped. Use --upgrade to refresh verified unedited installations.
Only --force with an explicit skill name can overwrite local edits.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = SCRIPT_DIR.parent
SKIP_DIRS = {"__pycache__", ".git", ".baseline"}
SKIP_SUFFIXES = {".skill", ".pyc"}
HARNESSES = ("generic", "pi", "claude-code", "codex")
USER_INVOKED_FIELD = "disable-model-invocation: true"
CODEX_POLICY = b"policy:\n  allow_implicit_invocation: false\n"
RECEIPT = ".moeller-skills-install.json"
RETIRED = {"clarify-change", "concise-output", "implement-workitem", "skill-routing",
           "verification-before-completion", "workflow-authorization"}
AGREEMENT_REMINDER = (
    "Review the Working agreement in AGENTS.md. Install it separately in your "
    "global instructions with the linked rules/ and references/ guides."
)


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
    directory = directory.resolve()
    for path in sorted(directory.rglob("*")):
        relative = path.relative_to(directory)
        if SKIP_DIRS.intersection(relative.parts) or path.suffix in SKIP_SUFFIXES:
            continue
        if path.is_symlink() or path.resolve() != path:
            raise ValueError(f"refusing linked file: {path}")
        if path.is_file():
            yield relative, path


def desired_files(skill: dict, harness: str) -> dict:
    result = {}
    for relative, path in files(skill["dir"]):
        if relative == Path(RECEIPT):
            raise ValueError(f"reserved installer filename: {path}")
        if relative == Path("SKILL.md"):
            text = overlay(path.read_text(encoding="utf-8"), harness, skill["invocation"])
            result[relative] = text.encode("utf-8")
        else:
            result[relative] = path.read_bytes()
    if harness == "codex" and skill["invocation"] == "user":
        policy = Path("agents/openai.yaml")
        if policy in result:
            raise ValueError("cannot overwrite a bundled agents/openai.yaml policy")
        result[policy] = CODEX_POLICY
    return result


def hashes(contents: dict) -> dict:
    return {path.as_posix(): hashlib.sha256(data).hexdigest() for path, data in contents.items()}


def install_record(name: str, harness: str, contents: dict) -> dict:
    return {"skill": name, "harness": harness, "files": hashes(contents)}


def legacy_digest(contents: dict) -> str:
    """Fingerprint a released file set across Windows/Unix checkout line endings."""
    data = {path: raw.replace(b"\r\n", b"\n") for path, raw in contents.items()}
    return hashlib.sha256(json.dumps(hashes(data), sort_keys=True).encode()).hexdigest()


def installed_files(target: Path) -> dict:
    return {rel: path.read_bytes() for rel, path in files(target) if rel != Path(RECEIPT)}


def read_receipt(target: Path) -> dict:
    receipt = target / RECEIPT
    record = json.loads(receipt.read_text(encoding="utf-8"))
    if (not isinstance(record, dict) or record.get("skill") != target.name
            or record.get("harness") not in HARNESSES or not isinstance(record.get("files"), dict)):
        raise ValueError(f"invalid install record: {receipt}")
    return record


def upgrade_conflicts(name: str, target: Path, current: dict) -> list[str]:
    receipt = target / RECEIPT
    if not receipt.exists():
        # A release fingerprint covers the whole file set, including names. A version
        # string alone cannot distinguish an old install from a customized one.
        releases = json.loads((SCRIPT_DIR / "legacy-installs.json").read_text(encoding="utf-8"))
        digest = legacy_digest(current)
        if any(digest in version.get(name, []) for version in releases.values()):
            return []
        return ["unrecognized installation without file hashes"]
    expected, actual = read_receipt(target)["files"], hashes(current)
    return sorted(p for p in expected.keys() | actual.keys() if expected.get(p) != actual.get(p))


def replace_file(path: Path, content: bytes, source: Path | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    temporary = Path(handle.name)
    try:
        with handle:
            handle.write(content)
        if source and source.is_file():
            shutil.copymode(source, temporary)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def copy_skill(name: str, skills: dict, dest: Path, harness: str, force: bool,
               previous: dict | None = None) -> None:
    source = skills[name]["dir"].resolve()
    target = dest.resolve() / name
    if target.is_symlink() or target.resolve() != target or target in (source, *source.parents) or source in target.parents:
        raise ValueError(f"unsafe installation target: {target}")
    desired = desired_files(skills[name], harness)
    if previous is not None:
        if installed_files(target) != previous:
            raise ValueError(f"files changed during preflight: {target}")
    elif target.exists():
        if not force:
            raise FileExistsError(target)
        shutil.rmtree(target)
    for relative, content in desired.items():
        if previous is None or previous.get(relative) != content:
            replace_file(target / relative, content, source / relative)
    if previous is not None:
        # Only unlink paths actually enumerated in the verified installation.
        # Never take deletion paths from the receipt, or remove ignored local data.
        for relative in previous.keys() - desired.keys():
            (target / relative).unlink()
    receipt = install_record(name, harness, desired)
    replace_file(target / RECEIPT, (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode())


def upgrade_harness(dest: Path, names: list[str]) -> str:
    """Avoid silently stripping installed user-only policies on a bare --upgrade."""
    found = set()
    for name in names:
        target = dest / name
        if not target.is_dir() or target.resolve() != target:
            continue
        receipt = target / RECEIPT
        if receipt.is_file() and not receipt.is_symlink():
            try:
                found.add(read_receipt(target)["harness"])
            except (OSError, ValueError):
                continue  # Report a broken record with its skill during preflight.
        elif (target / "agents/openai.yaml").is_file():
            found.add("codex")
        else:
            entry = target / "SKILL.md"
            if entry.is_file() and not entry.is_symlink():
                if entry.read_text(encoding="utf-8").startswith("---\n" + USER_INVOKED_FIELD + "\n"):
                    found.add("pi")  # Same overlay as Claude Code.
    found.discard("generic")
    if len(found) > 1:
        raise ValueError("Multiple installed harnesses detected. Select --harness explicitly.")
    return next(iter(found), "generic")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--dest", type=Path, required=True,
                        help="destination skills directory")
    parser.add_argument("--skill", action="append", default=None,
                        help="skill to install (repeatable; default: all)")
    parser.add_argument("--harness", choices=HARNESSES,
                        help="default: generic, or detect the installed harness on --upgrade")
    parser.add_argument("--apply", action="store_true",
                        help="write the files (default: dry run)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--force", action="store_true", help="overwrite only explicitly named skills")
    mode.add_argument("--upgrade", action="store_true", help="refresh unedited installations and dependencies")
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
    if args.harness is None:
        try:
            args.harness = upgrade_harness(dest, names) if args.upgrade else "generic"
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
    results = []
    retired = sorted(n for n in RETIRED - skills.keys() if (dest / n).is_dir())
    verified = {}
    failed = False
    for name in names:
        target = dest / name
        skill = skills[name]
        status = "would-write"
        conflicts = []
        try:
            if target.is_symlink() or target.resolve() != target:
                raise ValueError(f"refusing linked destination: {target}")
            desired = desired_files(skill, args.harness)
            if target.exists():
                if not target.is_dir():
                    raise ValueError(f"expected a skill directory: {target}")
                current = installed_files(target)
                if current == desired:
                    if (target / RECEIPT).is_file() and read_receipt(target) == install_record(name, args.harness, desired):
                        status = "unchanged"
                    else:
                        verified[name] = current
                        status = "would-track"
                elif args.upgrade:
                    conflicts = upgrade_conflicts(name, target, current)
                    if not conflicts:
                        verified[name] = current
                        status = "would-upgrade"
                elif not (args.force and name in requested):
                    conflicts = ["different contents, use --upgrade to check for edits"]
                if conflicts:
                    status = "conflict"
                    failed = True
                    print(f"{target}: {', '.join(conflicts)}. Review before --skill {name} --force.", file=sys.stderr)
        except (OSError, ValueError) as exc:
            print(exc, file=sys.stderr)
            failed = True
            status = "error"
        results.append({"skill": name, "invocation": skill["invocation"], "conflicts": conflicts,
                        "target": str(target), "status": status})

    if args.apply:
        for row in results:
            if not row["status"].startswith("would-"):
                continue
            if failed:
                row["status"] = "blocked"
                continue
            name = row["skill"]
            try:
                copy_skill(name, skills, dest, args.harness, args.force and name in requested,
                           previous=verified.get(name))
                row["status"] = "tracked" if row["status"] == "would-track" else "written"
            except (OSError, ValueError) as exc:
                print(exc, file=sys.stderr)
                row["status"] = "error"
                failed = True
    if args.json:
        print(json.dumps({"apply": args.apply, "harness": args.harness,
                          "dest": str(dest), "results": results,
                          "upgrade": args.upgrade, "retired": retired, "reminder": AGREEMENT_REMINDER}, indent=2))
    else:
        print(AGREEMENT_REMINDER)
        if retired:
            print("Retired skills still installed (preserve edits and remove separately): " + ", ".join(retired))
        print(f"Destination {dest} ({args.harness})")
        for row in results:
            print(f"  {row['status']:>11}  {row['skill']} ({row['invocation']}-invoked)")
        if not args.apply:
            print("dry run; pass --apply to write")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
