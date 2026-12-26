#!/usr/bin/env python3
"""dangling-refs.py

Purpose: Read-only blast-radius check. Find definitions (functions, methods,
classes) that a change removed or renamed, then list code that still refers to
them. Adapted from the "callers open" signal in DietrichGebert/ponytail
(hooks/band, MIT).
Inputs: --base <ref> (required): the branch or commit the change starts from.
--head <ref> (default HEAD), or --worktree to include uncommitted edits.
--after-merge searches the result of merging the change into the base, so it
also finds callers that the base gained meanwhile. Needs Git 2.38 or newer.
Outputs: JSON on stdout with removed definitions and remaining references.
With --after-merge also "merge" (clean, conflict or not checked) and "conflicts".
After a conflict, or without the check, the search covers the change alone.
"breaking" holds calls and imports; "mentions" holds other whole-word hits
(comments, strings, docs) for a human to judge. "still_defined" lists removed
names that another definition still has: moved, or a namesake whose callers this
script can't tell apart. "not_searched" lists names too common or short to search.
Check the callers of both yourself.
Exit codes: 0 nothing breaking found among the searched names, 1 breaking references found, 2 usage or git error.
Side effects: None on files, branches or index. --after-merge lets Git store
the merge result as unreferenced objects.

shortcut: regex definitions, not a parser. Misses nested, dynamic and
overloaded definitions, fields, routes, config keys and moved modules; upgrade to a language
server or tree-sitter when misses or noise start to matter.

Requires Python 3.9+, standard library only.
Usage: python scripts/dangling-refs.py --base origin/dev [--worktree | --after-merge]
"""

import argparse
import json
import os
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


def git(*args, stdin=""):
    # Bytes, not text mode: that would turn a lone \r inside a source line into a line break.
    result = subprocess.run(["git", *args], input=stdin.encode(), capture_output=True, check=False)
    if result.returncode not in (0, 1):  # git grep exits 1 when nothing matches
        raise RuntimeError(f"git {' '.join(args)}: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout.decode(errors="surrogateescape")  # paths go back to git unchanged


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
    # -z: paths come unquoted, so names outside ASCII work
    fields = iter(git("diff", "--name-status", "-z", "-M", anchor, *([head] if head else [])).split("\0")[:-1])
    for status in fields:
        old = next(fields)
        if status[:1] in "RC":
            new = next(fields)
            if status[:1] == "R":
                rows.append((old, new))
        elif status in "MD":
            rows.append((old, None if status == "D" else old))
    return [(old, new) for old, new in rows if ext_of(old) in DEFS]


def find_hits(names, head):
    """Map each name to its whole-word hits (path, line number, text) in one search of the tree."""
    hits = {name: [] for name in names}
    if not names:
        return hits
    rows = git("grep", "-z", "-n", "-I", "-w", "-E", "--no-color", "--no-column", "-f", "-",
               *(["--untracked"] if head is None else [head, "--"]),
               stdin="|".join(map(re.escape, names)))
    for row in rows.split("\n")[:-1]:
        path, lineno, text = row.split("\0", 2)
        if head is not None:
            path = path[len(head) + 1:]  # drop the "<ref>:" prefix
        for name in hits.keys() & {*re.findall(r"\w+", text), *re.findall(r"[\w$]+", text)}:
            hits[name].append((path, lineno, text))
    return hits


def merge_result(base, head):
    """Merge without touching the checkout. Return the merged tree, the state and the conflicting files."""
    try:
        parts = git("merge-tree", "--write-tree", "--name-only", "--no-messages", "-z", base, head).split("\0")
    except RuntimeError:
        parts = [""]  # Git before 2.38
    if not re.fullmatch(r"[0-9a-f]{40,64}", parts[0]):
        return None, "not checked", []
    conflicts = sorted({path for path in parts[1:] if path})
    return (None, "conflict", conflicts) if conflicts else (parts[0], "clean", [])


def main():
    parser = argparse.ArgumentParser(description="List references to definitions a change removed or renamed.")
    parser.add_argument("--base", required=True, help="ref the change starts from, e.g. origin/dev")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--head", default="HEAD", help="ref with the change (default HEAD)")
    group.add_argument("--worktree", action="store_true", help="compare against the working tree")
    parser.add_argument("--after-merge", action="store_true", help="search the merge of the change into the base")
    args = parser.parse_args()
    if args.after_merge and args.worktree:
        parser.error("--after-merge needs a commit, not --worktree")

    head = None if args.worktree else args.head
    try:
        os.chdir(git("rev-parse", "--show-toplevel").rstrip("\n"))  # search the whole tree from any folder
        anchor = git("merge-base", args.base, args.head if head else "HEAD").strip()
        if not anchor:
            raise RuntimeError(f"no merge base between {args.base} and the change")
        removed = {}
        for old, new in changed_files(anchor, head):
            gone = defs_in(old, show(anchor, old)) - (defs_in(new, show(head, new)) if new else set())
            for name in gone:
                removed.setdefault(name, old)

        tree, merge, conflicts = merge_result(args.base, head) if args.after_merge else (None, None, [])
        dangling, still_defined = [], []
        searched = sorted(name for name in removed if name not in GENERIC and len(name) >= 3)
        for name, hits in find_hits(searched, tree or head).items():
            places = [f"{path}:{lineno}" for path, lineno, text in hits if name in defs_in(path, text)]
            if places:  # moved, or a namesake: only a reader can tell whose callers remain
                still_defined.append({"name": name, "removed_from": removed[name], "defined_at": places})
                continue
            call = re.compile(rf"(?<![\w$]){re.escape(name)}\s*(?:<[^>]*>)?\s*\(")
            breaking, mentions = [], []
            for path, lineno, text in hits:
                entry = f"{path}:{lineno}: {text.strip()}"
                (breaking if call.search(text) or IMPORT.match(text) else mentions).append(entry)
            if breaking or mentions:
                dangling.append({"name": name, "defined_in": removed[name],
                                 "breaking": breaking, "mentions": mentions})
    except (RuntimeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    report = {"base": args.base, "head": "WORKTREE" if head is None else head, "removed": sorted(removed), "dangling": dangling,
              "still_defined": still_defined, "not_searched": sorted(removed.keys() - set(searched))}
    if args.after_merge:
        report.update(merge=merge, conflicts=conflicts)
    print(json.dumps(report, indent=2))
    return 1 if any(item["breaking"] for item in dangling) else 0


if __name__ == "__main__":
    sys.exit(main())
