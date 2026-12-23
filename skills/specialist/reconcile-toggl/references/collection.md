# Collection

## Every read

- Use the Azure skills' read identity, authentication and redaction rules. Call
  `az devops invoke` only with `--http-method GET`, the organization and a
  documented resource, route and API version. Never change CLI defaults.
- If the CLI cannot resolve a resource or version, the lookup failed, not the
  access. Check the documentation, then correct the call or send the same GET
  route through the Azure skill's transport. Do not guess names, install clients,
  switch identities or repeat a failed login.
- Follow every continuation token to the end, including those in response
  headers. Respect rate limits and wait times.
- Note the collection time and, for each source, what was read and what was left
  out. An empty answer means "nothing there" only if the read succeeded.

**Stop** if a capability is missing, a login fails, the inventory or a Toggl read
is incomplete, an accessible source fails or throttles, or a cursor repeats.
Report what was read, what failed, what was not attempted and which days are
affected.

**Continue and report** if a single project or repo is disabled or closed to the
user. List it, call the affected days partial and conclude nothing from the
missing part. If you cannot tell a local denial from a broken login, stop.

## Azure DevOps

1. **Inventory.** Page [projects](https://learn.microsoft.com/en-us/rest/api/azure/devops/core/projects/list?view=azure-devops-rest-7.1)
   in every state and [repositories](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/repositories/list?view=azure-devops-rest-7.1)
   with `includeHidden=true`. List [disabled repos](https://learn.microsoft.com/en-us/azure/devops/repos/git/repository-settings?view=azure-devops#disable-repository-setting)
   without reading them.
2. **Commits.** Page [branch refs](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/refs/list?view=azure-devops-rest-7.1)
   with `filter=heads/` in every readable repo, including unmerged branches.
   Page [pushes](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/pushes/list?view=azure-devops-rest-7.1)
   by all pushers from one day before the range until collection, with ref updates, and the
   [commits of each push](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/commits/get-push-commits?view=azure-devops-rest-7.1).
   Include nonzero old and new tips from deletions and rewrites. Page the
   [history](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/commits/get-commits?view=azure-devops-rest-7.1)
   with item links from each distinct tip, including heads without recent pushes.
   Check author and committer separately against all aliases and their respective
   timestamps. A push date or default date filter cannot establish both. Report
   any lost history, including the possibility of unreachable deleted branches.
3. **Work items.** Page `GET /{org}/_apis/wit/reporting/workitemrevisions?api-version=7.1-preview.2`
   ([docs](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/reporting-work-item-revisions/read-reporting-revisions-get?view=azure-devops-rest-7.1))
   with `includeIdentityRef=true` and `includeLatestOnly=false`. Send
   `startDateTime` for the first page only, then only `continuationToken`, until
   `isLastBatch` is true. Keep the user's creations, edits, moves and comments,
   dated by `System.ChangedDate` or the comment, whoever owns the item now. Read
   history and comments of these items with `fetch-work-item.py`.
4. **Pull requests.** Page active [PRs](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/pull-requests/get-pull-requests?view=azure-devops-rest-7.1)
   and PRs closed since the range began. For the latter set the status to `all` and
   the time range type to closed, because the defaults are active and created. Add
   older PRs that a link or an event names. Read commits, item links and threads
   once per PR with `fetch-pr-comments.py` or the CLI skill. Keep the user's dated
   creation, votes and comments, also on other people's PRs. A current vote has
   no date. Comments on PRs closed earlier are a blind spot. Report it and ask
   before reading the whole history.

Count a commit once by its full hash. Group squash results and
`refs/pull/<id>/merge` commits with their PR, and cherry-picks with their source
if a trailer or an identical change proves it. Read complete commit messages.
Azure also links `PR #56` in a message to work item 56, which is usually
unrelated. The PR's own item links win, and a revision that only adds such a link
is not work on the item.

## Human or automated

If `~/.agent-time.jsonl` exists, it holds one object per line, for example
`{"actor":"agent","repository":"shop","commit":"<full hash>","start":"2026-03-30T09:00:00+02:00","stop":"2026-03-30T09:15:00+02:00"}`.
Leave out commits whose repository and hash it attributes to an agent, even under
the user's name. Ask for a mapping if the format differs. Similar times prove
nothing.

Without a log entry or trailer, a commit under an identity shared with agents is
context, not proof of the user's work, so ask. A missing log is one line in the
notes and does not make a day partial.

## Toggl

- Use `toggl-track` with `--quota` and keep stderr separate. Read
  `GET /me/time_entries` with the `toggl_query` from `status`, and
  `GET /me/time_entries/current`. The query starts 42 days early to catch long
  entries that reach into the range, subject to the history limit. Report the
  actual lower bound and possible earlier starts. `meta` adds project and task names.
  At 1000 entries or more, replace that response with shorter periods covering
  the same bounds. Stop if a complete read is impossible.
- Track the [quota](https://engineering.toggl.com/docs/track/#api-quota) for
  `/me/...` separately from organization requests. Stop on throttle or exhaustion,
  report `resets_in` if known and never assume a missing counter means unlimited.
- Pass each response unchanged as a path or a separate nested array. A flat array
  counts as one response. The helper removes duplicates, other workspaces and
  entries outside the range.

## Repeated reviews

Read again whatever can change: inventory, pushes, revisions, PR threads and
Toggl entries. Commit contents and finished queries for past dates can be reused
if range, aliases and branch tips are the same. Say what was reused and from when.
