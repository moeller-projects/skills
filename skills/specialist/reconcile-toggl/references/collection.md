# Collection and coverage

## Read boundaries

Use the Azure skills' read-identity rules. The `azure-devops` item and PR
fetchers need known IDs. Use the installed Azure DevOps CLI skill's discovery
commands, including `az devops invoke` with explicit `--http-method GET`,
organization and verified resource, route and query parameters. Never change
CLI defaults. Follow each skill's authentication, redaction and stop rules.

A local CLI resource/version lookup failure is not proof of missing service
access. Verify the documented endpoint and API version before declaring that
capability unavailable. Correct the invocation or use the Azure skill's shared
GET transport for that verified route. A narrow, successful GET establishes
that route only; it does not complete collection. Do not guess resource names,
install another client, switch identities or retry authentication failures.
An unsupported generic metadata GET is not evidence that the actual resource
is unreadable. The stop rules below still apply to failed required service reads.

Freeze the collection instant. Convert consecutive Berlin midnights independently
to UTC. Include boundary context where filters are exclusive. Filter each
event by its own timestamp in `[start, end)`. Retain instants and actor IDs.
Follow continuation tokens (including header tokens surfaced by the CLI),
offsets or next pages to exhaustion. Honor rate limits and wait instructions.
Record targets, page progress, caps, warnings and the last successful step.

- **Stop** on missing capabilities, ambiguous scope, authentication failure,
  throttling that prevents completion, failed inventory, failed required
  operations on accessible sources, repeated or lost cursors, or incomplete
  Toggl pages. Report known inventory, failed and unattempted steps, affected
  dates and assumptions. Respect a dependency's explicit stop even for a
  single target.
- **Report and continue** when a specific project or repo is confirmed
  disabled or outside the user's read access. Retain its identity, reason and
  omitted activity in coverage. Distinguish a local denial from a broken
  credential or service-wide denial. If uncertain, stop. Label affected days
  partial and withhold conclusions or changes depending on omitted evidence.
  Known deleted-branch blind spots and absent optional logs also belong here.

## Azure DevOps

1. **Inventory.** Page [projects](https://learn.microsoft.com/en-us/rest/api/azure/devops/core/projects/list?view=azure-devops-rest-7.1)
   across states. List [repositories](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/repositories/list?view=azure-devops-rest-7.1)
   per project with `includeHidden=true`. Keep names, IDs, empty projects and
   read status. [Disabled repos](https://learn.microsoft.com/en-us/azure/devops/repos/git/repository-settings?view=azure-devops#disable-repository-setting)
   can remain discoverable. List them and skip their content reads.
2. **All branches.** Page [pushes](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/pushes/list?view=azure-devops-rest-7.1)
   from the lower bound through collection time, with ref updates and all
   pushers. Page [push commits](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/commits/get-push-commits?view=azure-devops-rest-7.1)
   and retain nonzero old/new tips to recover unmerged, rewritten or deleted
   history. Inventory [branch heads](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/refs/list?view=azure-devops-rest-7.1)
   under `heads/`. Group identical tips. Query [commits](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/commits/get-commits?view=azure-devops-rest-7.1)
   by distinct uncovered tip and date window with links. Avoid full history
   walks and repeated reads of covered history. A push timestamp alone cannot
   establish coverage of author dates. Check author and committer dates and
   aliases separately. Pushing someone else's commit proves no authorship.
3. **Work items.** Page [reporting revisions](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/reporting-work-item-revisions/read-reporting-revisions-get?view=azure-devops-rest-7.1)
   with historical revisions and identity references starting just before the
   lower bound. Include discussion changes, moved and reassigned items. Fetch
   candidate history and comments with `fetch-work-item.py` from `azure-devops`.
   Keep the user's creations, edits, state/area/iteration or project moves and
   comments. Use `System.ChangedDate` and the revision actor, plus each comment's
   author and timestamps. Do not filter by current assignment or last editor.
   The documented SDK route also supports direct GET
   `/{org}/_apis/wit/reporting/workitemrevisions?api-version=7.1-preview.2`.
   Set `includeLatestOnly=false` and `includeIdentityRef=true`; the first page
   uses `startDateTime` just before the lower bound. Subsequent pages use the
   returned `continuationToken`, not `startDateTime` as well. Stop only when
   `isLastBatch` is true; missing/repeated cursors are incomplete coverage.
   Keep discussion-only changes included. Route lookup and API-version errors
   are distinct from a failed read of this verified endpoint.
4. **Pull requests.** Page [PRs](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/pull-requests/get-pull-requests?view=azure-devops-rest-7.1)
   that were open during the window, including active PRs and completed or
   abandoned PRs closed since `FROM` (use the closed time filter). Add older
   PRs identified by dated activity or links. Check commits, item links and
   threads once per candidate via `fetch-pr-comments.py` and supported CLI
   reads. Keep only the user's dated creation, vote/review and comment events.
   Include comment-only participants. A current vote has no action date.
   Creation/closure filters cannot rule out later comments. Use a supported
   dated activity index if available. Otherwise disclose older closed PRs as
   a blind spot. If complete coverage needs historical thread reads, quantify
   the remaining scope and resolve it with the user before narrowing the
   search or expanding to all history. Never claim completeness from status.

Deduplicate by full commit hash, preserving branch, push and PR associations.
Trace squashes through PR membership and cherry-picks through source trailers
or verified equivalent changes. Group related hashes once. Flag uncertain
duplicates. Record known unrecoverable history. PR merge-ref commits under
`refs/pull/<id>/merge` can carry the user's identity; retain their exact hash/ref
provenance and group them with the PR rather than counting another work effort.
Text such as `PR #9560` can also create a direct Azure link to an unrelated work
item numbered 9560. Apply Phase 2's precedence to verified containing-PR links,
retain that conflict and distinguish link-maintenance revisions from substantive
work. Fetch complete commit messages before inspecting references or trailers.

## Runtime and rerun checks

On Windows, verify the same `py -3` runtime used for both helpers can load
`Europe/Berlin`. If its IANA data is unavailable, name that prerequisite and
request approval for the exact `py -3 -m pip install tzdata` command before any
installation. Recheck the zone afterwards; do not assume Python's presence
establishes timezone support.

Azure can return fractional timestamps with a different precision than Python
3.9 accepts. Preserve the source timestamp and normalize only the parsing copy
to six fractional digits, padding or truncating as needed. Check short and
seven-digit fractions as well as UTC offsets; do not drop timezone information.

On reruns, refresh mutable inventory, revisions, PR discussions and Toggl
entries. Immutable commit contents and a completed date-bounded history query
may be reused when the IDs, aliases, range and heads still match. Refresh
push/ref changes since the recorded cutoff and query any newly uncovered tips;
do not repeat every old branch history or present cached reads as fresh.
Retain the original first review unchanged and save a new proposal. Never copy
account profiles, secrets or raw logs into the repository; record account-specific
choices and read coverage only in the private review home.

When the user resumes work after an explicit interview, privately record the
confirmed choices, rationale, effects, source and remaining unknowns. Keep
user-confirmed facts distinct from service observations and inference. Apply
corrections only to their confirmed account, date and entries; do not generalize
a one-day billing choice into a permanent rule. Do not start a user-only interview
workflow implicitly. A final table displayed in chat does not refresh the saved
review: rebuild and display the exact row/payload preview in a new record before
any apply. Preserve the old records and do not transfer their approvals to
changed rows. An interview answer is not permission to write to a service.

## Human and agent activity

Prefer stable Azure IDs and verified aliases. Check optional JSONL locally.
Treat each line as an object. Recognize explicit actor, repository, full commit
hash and offset-bearing timestamps when available. For example,
`{"actor":"agent","repository":"shop","commit":"<full hash>","start":"2026-03-30T09:00:00+02:00","stop":"2026-03-30T09:15:00+02:00"}`.
Use a documented mapping for other formats. Report absent, malformed or
unmapped data. Match explicit automation provenance by repo and hash even
when the agent used the user's identity. Time coincidence alone cannot prove
who authored a commit. Without reliable provenance keep shared-identity
commits as context, check trailers and independent human actions, and ask
about uncertain attribution. Never credit agent runtime or assume a missing
log proves human work.

## Toggl Track

Resolve account and workspace IDs through `toggl-track`. Use its Core contract
and helper for [time entries](https://engineering.toggl.com/docs/track/api/time_entries/).
Read `GET /me/time_entries` in supported chunks and separately check
`GET /me/time_entries/current`. Start filters can omit earlier overlapping
entries. Initially include 42 days before the window, or less if a verified
bound suffices. The 42-day lookback alone cannot prove complete coverage.
Use a verified maximum, an overlap-aware read or user-confirmed earliest
possible start to establish coverage. Extend to that bound if needed. If
unresolved, flag the possible carry-in, show provisional totals and withhold
writes until resolved. Never silently search the entire account history.

Deduplicate by ID and filter by user, workspace and actual interval overlap.
Include zero-second entries starting in range. Verify ambiguous empty results.
Keep the full original time-entry records for Phase 4, including ID, update
marker, description, project, task, tags, billable flag, start, stop and
duration. Preserve false values. Resolve project names to IDs. Distinguish
running timers from duration-only records. Never invent a stop. Split across
midnights only for accounting and preserve the original interval and ID.
Do not propose changing time outside the review window.
