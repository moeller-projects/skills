#!/usr/bin/env python3
"""Package a skill directory into a distributable .skill file (a zip archive).

Validates the skill first; refuses to package when spec errors exist.
Warnings do not block packaging unless --strict is given. Also refuses files
that usually hold secrets and symbolic links that leave the skill or point to a
folder, because an archive is meant for others. It checks names, not contents.

Usage:
    python3 scripts/package_skill.py <skill-dir> [output-directory] [--strict]

Exit codes:
    0  package created
    1  validation errors or refused files (no package created)
    2  usage error
"""

import argparse
import fnmatch
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_skill import validate_skill  # noqa: E402

EXCLUDE_DIRS = {".git", "__pycache__", "node_modules", ".pytest_cache"}
SECRET_FILES = (
    ".env", ".env.*", "*.env", "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "*.keystore", "*.kdbx",
    "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", ".netrc", "_netrc", ".npmrc", ".pypirc",
    ".git-credentials", "credentials", "credentials.json", "secrets.json", "secrets.yaml", "secrets.yml",
)
SECRET_TEMPLATES = (".env.example", ".env.sample", ".env.template")


def refused_files(skill_dir):
    """Return one message for each file that must not be in a package."""
    problems = []
    for path in sorted(skill_dir.rglob("*")):
        rel = path.relative_to(skill_dir)
        if EXCLUDE_DIRS.intersection(rel.parts):
            continue
        if path.is_symlink():
            try:
                target = path.resolve()
            except (OSError, RuntimeError):  # Python up to 3.12 raises RuntimeError for a loop
                problems.append(f"'{rel.as_posix()}' is a symbolic link that can't be resolved")
                continue
            if skill_dir != target and skill_dir not in target.parents:
                problems.append(f"'{rel.as_posix()}' is a symbolic link that leaves the skill")
                continue
            if not target.is_file():
                problems.append(f"'{rel.as_posix()}' is a symbolic link to a folder or a missing file")
                continue
            names = {path.name.lower(), target.name.lower()}
        elif path.is_file():
            names = {path.name.lower()}
        else:
            continue
        if any(fnmatch.fnmatchcase(name, pattern) for name in names - set(SECRET_TEMPLATES) for pattern in SECRET_FILES):
            problems.append(f"'{rel.as_posix()}' usually holds secrets")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("skill_dir", type=Path)
    parser.add_argument("output_directory", type=Path, nargs="?", default=Path.cwd())
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    args = parser.parse_args()
    skill_dir, out_dir = args.skill_dir.resolve(), args.output_directory.resolve()
    if not skill_dir.is_dir():
        print(f"Error: skill directory not found: {skill_dir}", file=sys.stderr)
        sys.exit(2)

    result = validate_skill(skill_dir)
    for e in result["errors"]:
        print(f"ERROR   {e}", file=sys.stderr)
    for w in result["warnings"]:
        print(f"WARNING {w}", file=sys.stderr)
    refused = refused_files(skill_dir)
    for r in refused:
        print(f"REFUSED {r}", file=sys.stderr)
    if result["errors"] or refused or (args.strict and result["warnings"]):
        print("Packaging aborted — fix the problems above and re-run.", file=sys.stderr)
        sys.exit(1)

    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{skill_dir.name}.skill"
    files = [
        p for p in skill_dir.rglob("*")
        if p.is_file()
        and p.resolve() != target
        and p.suffix.lower() != ".skill"
        and not EXCLUDE_DIRS.intersection(p.relative_to(skill_dir).parts)
    ]
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(files):
            zf.write(p, arcname=f"{skill_dir.name}/{p.relative_to(skill_dir)}")
    print(json.dumps({
        "status": "packaged",
        "skill_dir": str(skill_dir),
        "output": str(target),
        "file_count": len(files),
    }))


if __name__ == "__main__":
    main()
