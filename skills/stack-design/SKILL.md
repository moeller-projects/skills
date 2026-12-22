---
name: stack-design
description: "Use when splitting changes into dependent PR layers and deciding ownership. For managing existing branches use the stack tools."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Stack Design
  version: "2.0.0"
  summary: Plan dependency-ordered PR layers and change ownership independently of the hosting tool.
  invocation: model
---

# Stack Design

Design the review boundaries; `gh-stack` and `git-stack` own their execution and
server-specific constraints. A review layer may depend on the layer below it:
it is not necessarily an independently deployable delivery slice.

## Plan before writing

1. Name the feature/story and decide whether a stack earns its overhead. Keep
   unrelated features, independent fixes, and independent refactors separate.
2. Order concerns by dependency. A consumer's dependency belongs in the same or
   a lower layer. Choose the smallest number of layers a reviewer can understand;
   a layer should have one purpose expressible in one sentence.
3. Keep behavior with its required tests/docs. Do not automatically create
   "all models", "all APIs", "all tests", and "all docs" layers. Separate a
   dependent concern when it has its own meaningful review boundary, audience,
   or diff size, not merely because its file type changed.
4. Name branches by repository convention, otherwise a shared topic and concern.
   The executing stack skill may require an ordered prefix. Infer names from the
   actual task rather than copying example names.
5. Establish the chain before implementation. Writing everything on one branch
   and splitting it later makes ownership and dependency mistakes harder to fix.

## Keep ownership explicit

- Stage only the owning layer's paths/hunks and inspect the staged diff. Several
  commits per layer are fine; each must serve that layer's concern.
- Commit the completed concern before creating the next layer so unrelated
  uncommitted changes do not drift into a new branch.
- For an existing stack, inspect its chain and path history before editing.
  Apply a lower layer's correction there, then propagate it using the executing
  skill's merge/rebase policy. Never prescribe one sync strategy for all servers.
- A trivial incidental fix may accompany its owning concern; unrelated work that
  becomes a separate effort belongs in another stack.

## Decisions and output

Choose technical boundaries from the evidence; do not require approval of an
obvious split.

Return the feature, ordered layers, each layer's purpose/dependencies/owned scope,
branch names, and any unresolved user decision to the caller. The caller handles
permissions, commands, publication, landing, and the final status report.
