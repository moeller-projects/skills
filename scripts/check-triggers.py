"""Score an offline lexical baseline or captured skill opens for the same prompts.

Use --ref REV for a previous catalog. For model runs supply --captures PATH,
a JSON map from case ID to a list of independent runs (arrays of skill names).
Only give the model the prompt and the installed catalog in a fresh session.
"""
import argparse
import collections
import json
import math
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills/specialist/skill-forge/scripts"))
from validate_skill import parse_frontmatter, repo_root, skill_dirs

ROOT = repo_root()


def descriptions(ref):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, encoding="utf-8")

    if ref:
        files = git("ls-tree", "-r", "--name-only", ref, "skills").splitlines()
        texts = (git("show", f"{ref}:{path}") for path in files if path.endswith("/SKILL.md"))
    else:
        texts = ((p / "SKILL.md").read_text(encoding="utf-8") for p in skill_dirs(ROOT))
    for text in texts:
        # The reviewed revision has one plain scalar that needs quoting to be discoverable.
        if ref and "\nname: test-strategy\n" in text:
            text = re.sub(r"(?m)^description: (Plan resilient .*)$", lambda m: "description: " + json.dumps(m[1]), text)
        header, _ = parse_frontmatter(text)
        if header["metadata"].get("invocation", "model") == "model":
            yield header["name"], header["description"].strip()


def ranker(catalog):
    def words(text):
        return set(re.findall(r"[a-z0-9]+", text.lower())) - set("a an and are as for from i in into is it me of on or the these this to we with".split())

    docs = {name: words(name + " " + desc) for name, desc in catalog.items()}
    freq = collections.Counter(word for doc in docs.values() for word in doc)
    weights = {word: math.log(1 + len(docs) / n) for word, n in freq.items()}

    def predict(prompt):
        query = words(prompt)
        scores = {name: math.fsum(weights[w] for w in doc & query) / math.sqrt(len(doc))
                  for name, doc in docs.items()}
        best = max(sorted(scores), key=scores.get)
        return [[best] if scores[best] else []]

    return predict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--ref")
    group.add_argument("--empty", action="store_true", help="score the no-skills control")
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--min-score", type=int, help="exit 1 below this number of passing prompts")
    args = parser.parse_args()
    cases = json.loads((ROOT / "evals/triggers.json").read_text(encoding="utf-8"))
    if args.min_score is not None and not 0 <= args.min_score <= len(cases):
        parser.error(f"--min-score must be between 0 and {len(cases)}")
    if args.empty and not args.captures:
        parser.error("--empty requires --captures")
    catalog = dict(descriptions(args.ref))
    captures = None
    if args.captures:
        try:
            captures = json.loads(args.captures.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        if not isinstance(captures, dict) or set(captures) != {case["id"] for case in cases}:
            parser.error("capture IDs must match all trigger cases exactly")
    else:
        predict = ranker(catalog)
    if args.empty:
        catalog = {}
    print("model opens" if captures is not None else "lexical top result", len(catalog), "model skills",
          sum(map(len, catalog.values())), "description characters")
    score = correct = total = 0
    for split in ("train", "validation"):
        results = []
        for case in cases:
            if case["split"] != split:
                continue
            key, skill = case["id"], case["skill"]
            if not args.empty and skill not in catalog:
                parser.error(f"missing target {skill}")
            runs = captures[key] if captures is not None else predict(case["prompt"])
            if not isinstance(runs, list) or not runs or not all(
                isinstance(r, list) and all(isinstance(s, str) and s in catalog for s in r) for r in runs
            ):
                parser.error(f"invalid capture for {key}")
            correct += sum((skill in r) == case["should_trigger"] for r in runs)
            total += len(runs)
            rate = sum(skill in r for r in runs) / len(runs)
            results.append((rate >= 0.5) == case["should_trigger"])
            print(key, "pass" if results[-1] else "miss", skill, f"{rate:.2f}", runs)
        print(split, sum(results), "/", len(results))
        score += sum(results)
    if captures is not None:
        print(f"correct individual decisions: {correct}/{total}")
    if args.min_score is not None:
        print(f"passing prompts: {score}/{len(cases)} (minimum {args.min_score})")
        if score < args.min_score:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
