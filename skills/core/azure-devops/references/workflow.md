# Workflow

## Read Flow

1. Determine whether the request targets a work item, PR comments, or both.
2. Resolve the required identifiers using the policy below. For a short PR link such as `https://dev.azure.com/acme/_git/shop-api/pullrequest/12`, use `shop-api` for both project and repository. Links on `https://<org>.visualstudio.com/` work too, also with a user name, a trailing slash, a query or a fragment.
3. Require `AZURE_DEVOPS_PAT` for network calls.
4. Fetch Azure DevOps work-item comments, paged update history, and current relations with GET-only scripts, alongside PR threads and metadata.
5. Normalize the work item payload, including comments, changed fields per update, related-work links and all other links, with `scripts/normalize-work-item.py`.
6. Emit the contract with `scripts/emit-handoff.py`, or run the full flow with `scripts/generate-handoff.py`.

## Resolve Read Identity Without Routine Checkpoints

Try available read-only evidence before asking the user. A request to fetch a
work item or PR permits the targeted GET-only resolution needed for that request;
it does not require separate approval of each inferred organization, project,
repository, or uniquely matched PR.

1. Prefer explicit identifiers or a validated Azure DevOps URL. Fill missing values from already verified context for this checkout, then its Git remotes. Explicit targets override checkout defaults; conflicting explicit inputs need clarification rather than silently dropping one.
2. Prefer an explicitly selected remote, otherwise the current branch's configured remote when applicable, otherwise the sole unambiguous Azure DevOps repository identity. Multiple remote names alone are not ambiguity if they resolve to the same repository. Do not select `origin` by name alone when distinct plausible targets remain. Re-resolve when the supplied target or checkout context changes.
3. Pipe the selected remote URL directly to `scripts/parse-git-remote.py`; never put a credential-bearing URL in argv or output. For example: `git remote get-url <remote> | python scripts/parse-git-remote.py`. Resolve only identifiers needed for the requested read; a work-item-only fetch does not require a repository ID.
4. Validate syntax and use narrowly scoped GET-only lookup/results to check the resolved identity and name/ID aliases. The parser's `inferred_project` is a hint, not proof: verify that shorthand inference against returned source or repository metadata. Missing or conflicting metadata leaves the identity unresolved. Never invent identifiers, search unrelated organizations, install tools, change CLI defaults, or switch authentication identities to make a guess work.
5. Once the target is unambiguous, fetch and continue without an approval round. Briefly state the selected non-secret identifiers and their basis in progress/output, not as a question. Reuse that resolution for subsequent reads in the same context; cross-check returned entity identity instead of repeatedly asking the user to confirm the same values.

Ask the user for a missing user-owned identifier or choice unresolved by
these checks, including conflicting explicit inputs. Return access blockers
honestly; an auth failure is not permission to guess a different organization or
project. Secret entry uses the harness's secure mechanism, never a clarification
menu. Keep read requests scoped to the verified target.

## Locate a Pull Request from the Current Branch

1. Prefer an explicit pull request URL or ID. Parse a URL with `scripts/parse-pr-url.py`. For an ID, resolve its organization, project, and repository using the read-identity policy above, then use the supplied ID without a branch lookup. An explicit local-review request does not need PR discovery.
2. Use `git branch --show-current` for the local branch. On detached HEAD, ask the user for the PR URL or ID. The configured branch remote helps select a repository, never a different source branch.
3. Search active PRs with `scripts/find-pull-request.py` using that local branch and resolved repository. If `truncated` is true, increase `--top` within the script's bound; a still-truncated result cannot establish uniqueness or absence. A fork can use the same branch name. If a candidate has a `fork_source`, it is your PR only if you work in that fork, so compare the repository with your push remote.
4. Automatically select a single active candidate only from a complete result matching the resolved repository and exact local source ref. Fetch its metadata and cross-check identity; report which PR was selected, without asking for confirmation. Investigate truncation/mismatches before routing a remaining material choice to the user; never select arbitrarily.
5. If none match, search completed PRs with `--status completed --top 3` for context only and report those results. Do not adopt a completed PR as the active target.

The remote parser returns decoded identifiers. Pass them directly to the comment fetcher or `generate-handoff.py`; comment fetching encodes URL path segments at the request boundary and also accepts identifiers already escaped in a PR URL without double-encoding them.

Run scripts using Python 3.9+ and its standard library: `python scripts/<name>.py`.

## Write Flow

1. Check that an approval covers this kind of action on this target, as `SKILL.md` says.
2. Generate dry-run output first.
3. Review endpoint, method, body, and PAT scope; collect only any missing permission against that plan.
4. Execute only with `--confirm` and an approval that covers the plan.
5. Return the Azure DevOps response or structured `WRITE_FAILED` error.

## Partial Flow

1. If one read source succeeds and the other source is unavailable, emit `normalization.status: partial`.
2. Record unavailable fields in `normalization.missing_fields`.
3. Do not fabricate missing values.

## Abort Conditions

- Missing PAT or auth env var for network calls
- Malformed PR URL
- Required identifiers still unresolved after read-only discovery, or conflicting targets
- Unsupported write action
- Write execution requested without explicit `--confirm`
