#!/usr/bin/env python3
"""Create an Azure DevOps pull request through a guarded dry-run-first POST.

Purpose: Create pull requests.
Inputs: CLI flags and ADO environment variables.
Outputs: Dry-run JSON or guarded API response.
Side effects: POSTs to Azure DevOps only with --confirm.
Requires Python 3.9+, standard library only. Run with: python scripts/create-pull-request.py
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ado_lib as lib

MAX_DESCRIPTION = 4000


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--organization", default=os.environ.get("ADO_ORGANIZATION"))
    parser.add_argument("--project", default=os.environ.get("ADO_PROJECT"))
    parser.add_argument("--repository-id", default=os.environ.get("ADO_REPOSITORY_ID"))
    parser.add_argument("--source-branch", required=True)
    parser.add_argument("--target-branch", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--description", default="")
    parser.add_argument("--reviewers-json", default="[]")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--work-item-id")
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    missing = [key for key in ("organization", "project", "repository_id", "source_branch", "target_branch", "title")
               if not (getattr(args, key) or "").strip()]
    if missing:
        lib.emit_blocker("MISSING_INPUT", missing, "Provide missing PR inputs.")
    try:
        reviewers = json.loads(args.reviewers_json)
        if not isinstance(reviewers, list):
            raise ValueError
    except ValueError:
        lib.emit_error("PARSE_FAILED", "parse", "Expected a reviewers array.", "Check --reviewers-json.")

    # Azure DevOps counts UTF-16 code units, as .NET does.
    length = len(args.description.encode("utf-16-le")) // 2
    if length > MAX_DESCRIPTION:
        lib.emit_error("PARSE_FAILED", "parse", f"The description has {length} characters. Azure DevOps allows {MAX_DESCRIPTION}.",
                       "Shorten the description, then preview it again.")

    def ref(branch):
        return branch if branch.startswith("refs/heads/") else "refs/heads/" + branch

    org = lib.quote_segment(args.organization, name="organization")
    project = lib.quote_segment(args.project, name="project")
    repo = lib.quote_segment(args.repository_id, name="repository_id")
    url = f"https://dev.azure.com/{org}/{project}/_apis/git/repositories/{repo}/pullrequests?api-version={lib.API_VERSION}"
    body = {"sourceRefName": ref(args.source_branch), "targetRefName": ref(args.target_branch),
            "title": args.title, "description": args.description}
    if reviewers:
        body["reviewers"] = reviewers
    if args.draft:
        body["isDraft"] = True
    if args.work_item_id is not None:
        if not re.fullmatch(r"[1-9][0-9]{0,9}", args.work_item_id) or int(args.work_item_id) > 2147483647:
            lib.emit_error("PARSE_FAILED", "parse", "Invalid work item id.", "Provide a positive integer.")
        body["workItemRefs"] = [{"id": args.work_item_id}]
    if not args.confirm:
        print(json.dumps({"action_type": "create-pull-request", "dry_run": True,
                          "requires_confirmation": True, "risk": "high", "method": "POST",
                          "url": url, "content_type": "application/json",
                          "required_scopes": ["Code: Read & write", "OAuth: vso.code_write"], "body": body}))
        return 0
    lib.require_pat()
    print(lib.http_write_json("POST", "application/json", url, json.dumps(body).encode(), label="create pull request"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
