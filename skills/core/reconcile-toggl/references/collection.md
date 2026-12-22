# Collection and coverage

## Read boundaries

Use the Azure skills' read-identity rules. The `azure-devops` item and PR
fetchers need known IDs. Use the installed Azure DevOps CLI skill's discovery
commands, including `az devops invoke` with explicit `--http-method GET`,
organization and verified resource, route and query parameters. Never change
CLI defaults. Follow each skill's authentication, redaction and stop rules.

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
duplicates. Record known unrecoverable history.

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
