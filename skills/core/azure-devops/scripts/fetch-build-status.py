#!/usr/bin/env python3
"""List the Azure Pipelines builds that ran for one commit of a pull request (GET only).

Inputs: the PR (URL, or identifiers and ADO environment variables) and --commit.
Outputs: JSON with the newest build per pipeline for exactly that commit, its result and its
steps. "builds" is empty when none ran. Structured BLOCKER/ERROR output on stderr.
Side effects: Read-only Azure DevOps API requests. The PAT needs Build: Read and Code: Read.
Requires Python 3.9+, standard library only. Run with: python scripts/fetch-build-status.py

A PR build runs on the merge of source and target. Its own version is therefore the merge
commit, and the reviewed commit is a parent of it. Any other build must have built the
reviewed commit itself, because a later commit on the branch has it as a parent too.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ado_lib as lib

MAX_BUILDS = 50
SHA = re.compile(r"[0-9a-f]{40}")


def get(url: str, label: str):
    try:
        data = lib.http_get_json(url, label=label, error_code="FETCH_FAILED", error_message=f"Failed to fetch {label}.",
                                 error_recovery="", raise_errors=True)
    except lib.AdoRequestError as exc:
        if exc.http_status == 404:
            return {}
        if exc.http_status in (401, 403):
            lib.emit_blocker("MISSING_AUTH", ["AZURE_DEVOPS_PAT with Build: Read and Code: Read"],
                             f"The PAT may not read the {label}. Add the scope, or ask the user for the build result.")
        lib.emit_error(exc.code, exc.stage, str(exc), "Check the identifiers and network, or ask the user for the build result.")
    if not isinstance(data, dict):
        lib.emit_error("PARSE_FAILED", "parse", f"Unexpected {label} response.", "Ask the user for the build result.")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    parser.add_argument("--pull-request-url")
    parser.add_argument("--organization")
    parser.add_argument("--project")
    parser.add_argument("--repository-id")
    parser.add_argument("--pull-request-id")
    parser.add_argument("--commit", required=True, help="full ID of the reviewed commit")
    args = parser.parse_args()
    commit = args.commit.lower()
    if not SHA.fullmatch(commit):
        lib.emit_error("PARSE_FAILED", "parse", "Expected a full commit ID.", "Use git rev-parse <commit>.")
    target = lib.pull_request_target(args)
    number = target["pull_request_id"]
    org, project, repo = (lib.quote_segment(target[key], name=key) for key in ("organization", "project", "repository_id"))
    root = f"https://dev.azure.com/{org}/{project}"
    git = f"{root}/_apis/git/repositories/{repo}"
    version = f"api-version={lib.API_VERSION}"

    pull = get(f"{git}/pullRequests/{number}?{version}", "pull request")
    repository = pull.get("repository") if isinstance(pull.get("repository"), dict) else {}
    if pull.get("pullRequestId") != number or not repository.get("id"):
        lib.emit_error("PARSE_FAILED", "parse", "The response isn't the requested pull request.", "Check the identifiers.")

    merge_branch = f"refs/pull/{number}/merge"
    builds, truncated = {}, False
    for branch in (merge_branch, pull.get("sourceRefName")):
        if not branch:
            continue
        query = urlencode({"repositoryId": repository["id"], "repositoryType": "TfsGit", "branchName": branch,
                           "queryOrder": "queueTimeDescending", "$top": MAX_BUILDS})
        found = get(f"{root}/_apis/build/builds?{query}&{version}", "builds").get("value") or []
        truncated = truncated or len(found) >= MAX_BUILDS
        builds.update((build["id"], build) for build in found if isinstance(build, dict) and build.get("id"))

    parents: dict[str, bool] = {}

    def ran_for_commit(build: dict) -> bool:
        built = str(build.get("sourceVersion") or "").lower()
        if built == commit or build.get("sourceBranch") != merge_branch or not SHA.fullmatch(built):
            return built == commit
        if built not in parents:
            parents[built] = commit in (get(f"{git}/commits/{built}?{version}", "commit").get("parents") or [])
        return parents[built]

    newest: dict[object, dict] = {}
    for build in sorted(builds.values(), key=lambda item: item["id"], reverse=True):
        definition = build.get("definition") if isinstance(build.get("definition"), dict) else {}
        if definition.get("id") in newest or not ran_for_commit(build):
            continue
        records = get(f"{root}/_apis/build/builds/{build['id']}/timeline?{version}", "build steps").get("records") or []
        steps = sorted((item for item in records if isinstance(item, dict) and item.get("type") == "Task"),
                       key=lambda item: str(item.get("startTime") or ""))
        newest[definition.get("id")] = {
            "id": build["id"],
            "pipeline": definition.get("name"),
            "status": build.get("status"),
            "result": build.get("result"),
            "built_commit": build.get("sourceVersion"),
            "finish_time": build.get("finishTime"),
            "url": f"{root}/_build/results?buildId={build['id']}",
            "steps": [{"name": item.get("name"), "result": item.get("result")} for item in steps],
        }
    print(json.dumps(lib.redact_value({"pull_request_id": number, "commit": commit, "truncated": truncated,
                                       "builds": list(newest.values())})))
    return 0


if __name__ == "__main__":
    sys.exit(main())
