# Azure CLI publication

Read installed `skill://azure-devops-cli` and its repos/PR reference before using Azure CLI operations. Availability of a skill is not proof that `az`, the Azure DevOps extension, or authentication works. Check read-only availability and identity first, with automatic extension installation disabled. Do not install extensions, log in interactively, persist CLI defaults, or expose credentials without explicit permission. Supply organization, project, repository, source, and target explicitly rather than relying on mutable defaults or automatic Git detection.

For a new same-repository PR, the CLI operation has this shape after resolving all values and approving the title/body:

```text
az repos pr create --organization <org-url> --project <project> --repository <repo-id> --source-branch <work-branch> --target-branch <base-branch-without-remote> --title '<approved-title>' --description "$(cat <body-file>)" --draft true --work-items <work-item-id> --detect false --output json
```

`publication.md` says how to write the body file and quote the title. The shell doesn't run text that comes out of `$(cat ...)`. Outside a POSIX shell, pass each value via an argument API instead. For multiline/long Windows text, follow the installed CLI skill's long-comment guidance and supported file-input path; never invent an `@file` convention. Do not expose secrets through command previews. Do not enable auto-complete, automatic source deletion, votes, or work-item transitions.
