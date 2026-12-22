#!/usr/bin/env python3
"""dangling-refs.py

Purpose: Read-only blast-radius check. Find definitions (functions, methods,
classes) that a change removed or renamed, then list code that still refers to
them. Adapted from the "callers open" signal in DietrichGebert/ponytail
(hooks/band, MIT).
Inputs: --base <ref> (required): the branch or commit the change starts from.
--head <ref> (default HEAD), or --worktree to include uncommitted edits.
Outputs: JSON on stdout with removed definitions and remaining references.
"breaking" holds calls and imports; "mentions" holds other whole-word hits
(comments, strings, docs) for a human to judge.
Exit codes: 0 nothing breaking, 1 breaking references found, 2 usage or git error.
Side effects: None. Runs read-only git commands only.

shortcut: regex definitions, not a parser. Misses nested, dynamic and
overloaded definitions, fields, routes, config keys and moved modules; upgrade to a language
server or tree-sitter when misses or noise start to matter.

Requires Python 3.9+, standard library only.
Usage: python scripts/dangling-refs.py --base origin/dev [--worktree]
"""

import argparse
import json
import re
import subprocess
import sys

_CS_MODS = r"(?:(?:public|private|protected|internal|static|async|override|virtual|sealed|abstract|partial|extern|unsafe|new|readonly)\s+)"
_CS_TYPE = r"[\w.?\[\]]+(?:<[^()]*?>)?[?\[\]]*"
DEFS = {
    ".py": [r"^\s*(?:async\s+)?def\s+([A-Za-z_]\w*)", r"^\s*class\s+([A-Za-z_]\w*)"],
    ".js": [r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\*?\s+([A-Za-z_$][\w$]*)",
            r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>",
            r"^\s*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+([A-Za-z_$][\w$]*)"],
    ".go": [r"^func\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)", r"^type\s+([A-Za-z_]\w*)"],
    ".rs": [r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?fn\s+(\w+)",
            r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:struct|enum|trait)\s+(\w+)"],
    ".cs": [rf"^\s*{_CS_MODS}+{_CS_TYPE}\s+([A-Za-z_]\w*)\s*(?:<[^>]*>)?\s*\(",
            rf"^\s*{_CS_MODS}*(?:class|interface|record|struct|enum)\s+([A-Za-z_]\w*)"],
    ".kt": [r"^\s*(?:(?:public|private|protected|internal|override|suspend|inline|open|abstract)\s+)*fun\s+(?:<[^>]*>\s*)?(?:[\w.]+\.)?([A-Za-z_]\w*)\s*\(",
            r"^\s*(?:(?:public|private|protected|internal|open|abstract|data|sealed)\s+)*(?:class|interface|object)\s+([A-Za-z_]\w*)"],
}
for alias, lang in ((".jsx", ".js"), (".ts", ".js"), (".tsx", ".js"), (".mjs", ".js"),
                    (".cjs", ".js"), (".java", ".cs")):
    DEFS[alias] = DEFS[lang]
DEFS = {ext: [re.compile(p, re.M) for p in pats] for ext, pats in DEFS.items()}

# Names too generic for a whole-tree search to mean anything (list from ponytail's band).
GENERIC = {"main", "init", "run", "get", "set", "test", "setup", "open", "close", "read",
           "write", "start", "stop", "load", "save", "update", "create", "delete",
           "handle", "render", "index", "new", "call", "apply"}
KEYWORDS = {"if", "for", "while", "switch", "catch", "return", "using", "lock", "foreach", "nameof"}
IMPORT = re.compile(r"^\s*(?:from\s+\S+\s+import\b|import\b|using\b|export\s*\{|.*\brequire\s*\()")


def git(*args):
    result = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8",
                            errors="replace", check=False)
    if result.returncode not in (0, 1):  # git grep exits 1 when nothing matches
        raise RuntimeError(f"git {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout


def ext_of(path):
    dot = path.rfind(".")
    return path[dot:].lower() if dot > path.rfind("/") else ""


def defs_in(path, text):
    names = set()
    for pattern in DEFS.get(ext_of(path), []):
        for match in pattern.finditer(text):
            name = match.group(1)
            if name not in KEYWORDS and not (name.startswith("__") and name.endswith("__")):
                names.add(name)
    return names


def show(rev, path):
    if rev is None:
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                return handle.read()
        except OSError:
            return ""
    return git("show", f"{rev}:{path}")


def changed_files(anchor, head):
    rows = []
    for line in git("diff", "--name-status", "-M", anchor, *([head] if head else [])).splitlines():
        parts = line.split("\t")
        status = parts[0][:1]
        if status in "MD":
            rows.append((parts[1], None if status == "D" else parts[1]))
        elif status == "R":
            rows.append((parts[1], parts[2]))
    return [(old, new) for old, new in rows if ext_of(old) in DEFS]


def main():
    parser = argparse.ArgumentParser(description="List references to definitions a change removed or renamed.")
    parser.add_argument("--base", required=True, help="ref the change starts from, e.g. origin/dev")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--head", default="HEAD", help="ref with the change (default HEAD)")
    group.add_argument("--worktree", action="store_true", help="compare against the working tree")
    args = parser.parse_args()

    head = None if args.worktree else args.head
    try:
        anchor = git("merge-base", args.base, args.head if head else "HEAD").strip()
        if not anchor:
            raise RuntimeError(f"no merge base between {args.base} and the change")
        removed = {}
        for old, new in changed_files(anchor, head):
            gone = defs_in(old, show(anchor, old)) - (defs_in(new, show(head, new)) if new else set())
            for name in gone:
                removed.setdefault(name, old)

        dangling = []
        for name, defined_in in sorted(removed.items()):
            if name in GENERIC or len(name) < 3:
                continue
            grep = ["grep", "-n", "-I", "-w", "-e", name] + (["--untracked"] if head is None else [head, "--"])
            hits = []
            for row in git(*grep).splitlines():
                if head is not None:
                    row = row.split(":", 1)[1]  # drop the "<ref>:" prefix
                path, _, rest = row.partition(":")
                lineno, _, text = rest.partition(":")
                hits.append((path, lineno, text))
            if any(name in defs_in(path, text) for path, _, text in hits):
                continue  # still defined somewhere: moved, not removed
            call = re.compile(rf"(?<![\w$]){re.escape(name)}\s*(?:<[^>]*>)?\s*\(")
            breaking, mentions = [], []
            for path, lineno, text in hits:
                entry = f"{path}:{lineno}: {text.strip()}"
                (breaking if call.search(text) or IMPORT.match(text) else mentions).append(entry)
            if breaking or mentions:
                dangling.append({"name": name, "defined_in": defined_in,
                                 "breaking": breaking, "mentions": mentions})
    except (RuntimeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps({"base": args.base, "head": "WORKTREE" if head is None else head,
                      "removed": sorted(removed), "dangling": dangling}, indent=2))
    return 1 if any(item["breaking"] for item in dangling) else 0


if __name__ == "__main__":
    sys.exit(main())
