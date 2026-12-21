# Azure DevOps commands

Run `az` inside the clone: the organization, project, and repository are detected from the remote. If
detection fails, add `--org`, `--project`, and `--repository`. The examples use the three-layer stack
from `SKILL.md`; substitute your own names.

## Contents

- [Open the PRs](#open-the-prs)
- [Read the state](#read-the-state)
- [Land](#land)
- [CI for the layers](#ci-for-the-layers)
- [Auto-complete and drafts](#auto-complete-and-drafts)
- [Retarget a PR](#retarget-a-pr)

## Open the PRs

Create them bottom-up and keep the IDs:

```bash
pr1=$(az repos pr create -s stack/billing/1-schema -t main --title "1/3 Invoice schema (landing PR)" --query pullRequestId -o tsv)
pr2=$(az repos pr create -s stack/billing/2-api -t stack/billing/1-schema --title "2/3 Invoice endpoints" --query pullRequestId -o tsv)
pr3=$(az repos pr create -s stack/billing/3-ui -t stack/billing/2-api --title "3/3 Invoice screens" --query pullRequestId -o tsv)
```

- `--work-items <ids>` links work items and `--reviewers <names>` adds reviewers; both take
  space-separated values. No policy adds reviewers to PRs 2 and 3, because they target stack
  branches, so add them here.
- Fill `assets/templates/pr-description.md` once per PR and write it with
  `az repos pr update --id "$pr2" --description "$(cat pr2.md)"`. A description holds at most 4000
  characters.

## Read the state

```bash
az repos pr list -s stack/billing/2-api --status active --query "[].{id:pullRequestId,target:targetRefName}" -o table
az repos pr show --id "$pr2" --query "{status:status,target:targetRefName,merge:mergeStatus,autoComplete:autoCompleteSetBy.displayName,votes:reviewers[].vote}"
az repos pr policy list --id "$pr1" -o table    # the trunk's checks on the landing PR
```

- Votes: `10` approved, `5` approved with suggestions, `0` no vote, `-5` waiting for the author,
  `-10` rejected.
- `mergeStatus` `conflicts`: merge the target into the layer first (`recovery.md`).
- PRs 2 and 3 have no policies, so `policy list` shows nothing for them; the CI build of the layer
  branch is their check.

## Land

Only within the matching landing/completion/deletion grant assessed in `SKILL.md`; no repeated
human confirmation is needed for each covered layer. Run these steps separately, never as one pasted
batch. Stop on any command failure. Before each completion, fetch its source branch, refresh the PR,
and verify source, target, approvals, and checks at the current source revision.

After **each** completion command, run this query for that PR:

```bash
az repos pr show --id <id> --query "{status:status,source:lastMergeSourceCommit.commitId}"
```

Do not advance until `status` is `completed`. If completion is pending, fails, or cannot be verified,
stop and report the state. Record the returned source SHA for `SKILL.md`'s cleanup checks.

1. Complete PR 3 into layer 2, then apply the completion check above:

   ```bash
   az repos pr update --id "$pr3" --status completed --squash false --delete-source-branch true
   ```

2. After PR 3 is confirmed completed, refresh PR 2 and its current-source approvals and CI. Complete
   it into layer 1, then apply the same completion check:

   ```bash
   az repos pr update --id "$pr2" --status completed --squash false --delete-source-branch true
   ```

3. After PR 2 is confirmed completed, refresh PR 1:

   ```bash
   az repos pr show --id "$pr1" --query "{merge:mergeStatus,source:lastMergeSourceCommit.commitId,votes:reviewers[].vote}"
   az repos pr policy list --id "$pr1" -o table
   ```

   Inspect the results; printing them is not a passing check. Proceed only when the whole feature's
   current source revision has the required approvals and passing policies. Then complete PR 1 and
   apply the completion check before cleanup:

   ```bash
   az repos pr update --id "$pr1" --status completed --squash true --delete-source-branch true
   ```

- PRs 2 and 3 must use merge commits, so no layer's commits are rewritten. Inspect each PR's
  `completionOptions.mergeStrategy` before completing: a stored strategy overrides `--squash`.
  If it conflicts with the intended strategy, select the correct strategy on the PR's web page.
- PR 1 uses the trunk's usual merge type. When no explicit merge strategy is stored, `--squash true`
  gives one commit for the feature and `--squash false` keeps every layer commit and merge. The CLI
  can only switch squash on or off. For a rebase or semi-linear merge, complete PR 1 on its web page,
  and read `variants.md` first: ripple merges inside the stack and rebase completions do not mix well.
- Landing PRs 3 and 2 adds commits to layer 1, so PR 1's policies evaluate the whole feature again, and
  a "reset votes when new changes are pushed" setting on the trunk clears its approvals. Ask its
  reviewers to approve again; the description links the layer PRs they already reviewed.
- If a required policy blocks PR 1, fix the cause. Never add `--bypass-policy` unless the user asks.

## CI for the layers

Policies apply by target branch, so PRs into stack branches get none of the trunk's build validation.
Branch policies on stack branches are not the fix: any policy on a branch makes Azure DevOps require a
PR for every change to it and refuse to delete it, which breaks the ripple and the cleanup. Build every
layer on push instead; CI triggers accept wildcards:

```yaml
trigger:
- main
- stack/*
```

The landing PR keeps the trunk's full build validation.

## Auto-complete and drafts

- Auto-complete completes a PR once its policies pass and it can merge. Never set it on a stack PR
  before landing. `autoCompleteSetBy` must be empty in `az repos pr show`; clear it with
  `az repos pr update --id <id> --auto-complete false`.
- Drafts skip automatic build validation, disable voting, and do not add required reviewers. That is
  why every stack PR is published from the start.

## Retarget a PR

`az repos pr update` cannot change a PR's target. On the PR page, use **More actions → Change target
branch**, or call the REST API with the Entra token of your `az login` session:

```bash
az rest --method patch \
  --resource 499b84ac-1321-427f-aa17-267ca6975798 \
  --url "https://dev.azure.com/<org>/<project>/_apis/git/repositories/<repo>/pullrequests/<id>?api-version=7.1" \
  --body '{"targetRefName": "refs/heads/<new target>"}'
```

After a retarget, select **Restart merge** on the PR page to refresh its merge preview and diff.
