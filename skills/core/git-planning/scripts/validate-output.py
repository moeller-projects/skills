#!/usr/bin/env python3
"""Validate a Git Planning output contract from stdin; never execute its commands."""

import json
import re
import sys
import shlex

SECTIONS = ("context:", "branch_strategy:", "commit_plan:", "operations:", "safety_notes:", "rollback:")


SHELLS = {"bash", "sh", "dash", "zsh", "ksh", "pwsh", "powershell"}


def destructive(command: str) -> bool:
    """Recognize common Git hazards, including later commands in a shell chain.

    Without the repository, `git checkout name` can be a branch or a path. A name
    with a file extension counts as a path; a bare folder name goes unnoticed.
    """
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()")
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        words = list(lexer)
    except ValueError:
        return True
    for i, word in enumerate(words):
        program = re.split(r"[\\/]", word)[-1].lower().removesuffix(".exe")
        script = words[i + 1:i + 2] if program == "eval" else next(
            ([text] for flag, text in zip(words[i + 1:], words[i + 2:]) if re.fullmatch(r"(?i)-[a-z]*c|-command", flag)),
            []) if program in SHELLS else []
        if any(map(destructive, script)):
            return True
        if program != "git":
            continue
        args = []
        for arg in words[i + 1:]:
            if re.fullmatch(r"[;&|()]+", arg):
                break
            args.append(arg)
        # Skip common global options, including ones with separate values.
        while args and args[0].startswith("-"):
            del args[:2 if args[0] in ("-C", "-c", "--git-dir", "--work-tree") else 1]
        if not args:
            continue
        op, *args = args
        flags = args[:args.index("--")] if "--" in args else args
        force = any(re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", a) or a.split("=")[0] in
                    ("--force", "--force-with-lease") for a in flags)
        short = "".join(a[1:] for a in flags if re.fullmatch(r"-[a-zA-Z]+", a))
        if op in ("rebase", "filter-branch", "filter-repo") or (
                op == "reset" and {"--hard", "--merge", "--keep"} & set(flags)):
            return True
        if op == "worktree" and args[:1] == ["remove"] and force:
            return True
        if op == "reflog" and args and args[0] in ("expire", "delete", "drop") and "--dry-run" not in flags:
            return True
        if op == "gc" and any(a in ("--prune=now", "--prune=all") for a in flags):
            return True
        if op == "clean" and not any(a == "--dry-run" or re.fullmatch(r"-[a-df-zA-Z]*n[a-zA-Z]*", a) for a in flags):
            return True
        if op == "restore":
            staged = "--staged" in flags or "S" in short
            if not staged or "--worktree" in flags or "W" in short or force:
                return True
        if op in ("checkout", "switch") and (
                force or "--discard-changes" in flags or "--force-create" in flags or "--" in args or "." in args
                or ("B" if op == "checkout" else "C") in short):
            return True
        if op == "checkout" and not {"-b", "--orphan", "-t", "--track"} & set(flags):
            names = [a for a in args if not a.startswith("-")]
            if len(names) > 1 or any(re.search(r"\.[A-Za-z]\w*$", a) for a in names):
                return True
        if op == "tag" and (force or "d" in short or "--delete" in flags):
            return True
        if op == "rm" and force and "--cached" not in flags:
            return True
        if op == "stash" and any(a in ("clear", "drop") for a in args):
            return True
        if op == "push" and (force or "--mirror" in flags or "--delete" in flags or "-d" in flags or "--prune" in flags
                             or any(a.startswith(("+", ":")) for a in args)):
            return True
        if op == "update-ref" or (op == "branch" and (force or set("DMC") & set(short))):
            return True
    return False


def _value(block: str, field: str) -> str:
    match = re.search(rf"^[ \t]*(?:-[ \t]+)?{re.escape(field)}:[ \t]*([^\r\n]*)$", block, re.MULTILINE)
    return match.group(1).strip() if match else ""


def _section(text: str, name: str) -> str:
    match = re.search(rf"^{re.escape(name)}[ \t]*\n(?P<body>.*?)(?=^[a-z_]+:[ \t]*$|\Z)", text, re.MULTILINE | re.DOTALL)
    return match.group("body") if match else ""


def _require_fields(errors: list[str], block: str, label: str, fields: tuple[str, ...]) -> None:
    for field in fields:
        if not _value(block, field):
            errors.append(f"{label} missing {field}")


def _items(block: str) -> list[str]:
    starts = list(re.finditer(r"(?m)^- ", block))
    return [
        block[start.start():starts[index + 1].start() if index + 1 < len(starts) else len(block)]
        for index, start in enumerate(starts)
    ]


def validate(text: str) -> list[str]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    errors: list[str] = []
    for section in SECTIONS:
        if len(re.findall(rf"^{re.escape(section)}[ \t]*$", text, re.MULTILINE)) > 1:
            errors.append(f"duplicate section: {section}")
        if re.search(rf"^{re.escape(section)}\s*$", text, re.MULTILINE) is None:
            errors.append(f"missing section: {section}")
        elif not _section(text, section).strip():
            errors.append(f"empty section: {section}")

    _require_fields(errors, _section(text, "context:"), "context", ("goal", "publication", "collaborators"))
    _require_fields(errors, _section(text, "branch_strategy:"), "branch_strategy", ("branch", "parent_or_base", "choice", "rationale"))

    commit_block = _section(text, "commit_plan:")
    commits = _items(commit_block)
    if not commits:
        errors.append("commit_plan must contain at least one '- commit:' item")
    for index, block in enumerate(commits, 1):
        label = f"commit {index}"
        _require_fields(errors, block, label, ("commit", "message", "breaking_footer"))
        message = _value(block, "message")
        if message and not re.match(r"^[a-z]+(?:\([^)]+\))?!?: [a-zA-Z0-9`][^\n]*(?<!\.)$", message):
            errors.append(f"{label} message must use type(scope): imperative description without a trailing period")
        footer = _value(block, "breaking_footer")
        if not footer or (footer.lower() != "none" and not footer.startswith("BREAKING CHANGE:")):
            errors.append(f"{label} breaking_footer must be none or start with BREAKING CHANGE:")

    operations_block = _section(text, "operations:")
    operation_headers = re.findall(r"(?m)^- id: (\S+)\s*$", operations_block)
    blocks = _items(operations_block)
    if not blocks:
        errors.append("operations must contain at least one '- id: O-NN' item")
    if len(blocks) != len(operation_headers):
        errors.append("operations contains malformed or unparseable items")
    if re.search(r"(?m)^- (?!id:\s*)\S", operations_block):
        errors.append("operations contains malformed or unparseable items")
    for index, block in enumerate(blocks, 1):
        label = f"operation {index}"
        operation_id = _value(block, "id")
        expected = f"O-{index:02d}"
        if operation_id != expected:
            errors.append(f"{label} id must be {expected}; unknown or out-of-order operation id: {operation_id or '<missing>'}")
        _require_fields(errors, block, label, ("command", "rationale", "risk", "confirmation", "blast_radius", "rollback"))
        command = _value(block, "command")
        risk = _value(block, "risk")
        confirmation = _value(block, "confirmation")
        blast = _value(block, "blast_radius")
        rollback = _value(block, "rollback")
        if risk not in ("safe", "cautious", "destructive"):
            errors.append(f"{label} invalid risk tier")
        if len(re.findall(r"(?m)^[ \t]*command:", block)) != 1:
            errors.append(f"{label} must contain one command")
        if risk == "destructive" or destructive(command):
            if risk != "destructive":
                errors.append(f"{label} unsafe history command must use risk: destructive")
            if not re.match(r"(?:REQUIRED|GRANTED):\s*\S", confirmation):
                errors.append(f"{label} destructive operation requires confirmation: REQUIRED: <missing grant> or GRANTED: <matching grant and source>")
            if not blast:
                errors.append(f"{label} destructive operation requires blast_radius")
            if not rollback or rollback.lower() == "not_applicable":
                errors.append(f"{label} destructive operation requires an exact rollback command")

    return errors


def main() -> None:
    if "--help" in sys.argv[1:]:
        print("Usage: validate-output.py < plan.txt\nValidate Git Planning output contract mechanics; does not execute or authorize commands.")
        return
    errors = validate(sys.stdin.read())
    result = {"valid": not errors, "errors": errors}
    print(json.dumps(result))
    if errors:
        print("INVALID output:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
