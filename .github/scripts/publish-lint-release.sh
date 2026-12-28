#!/usr/bin/env bash
set -euo pipefail

if draft=$(gh release view "$TAG" --json isDraft --jq .isDraft); then
  test "$draft" = true
else
  tag_args=(--verify-tag)
  if [[ "$DRY_RUN" == true ]]; then
    tag_args=(--target "$GITHUB_SHA")
  fi
  gh release create "$TAG" "${tag_args[@]}" --draft --title "$TAG" --notes-file "$RUNNER_TEMP/plan/notes.md"
fi
gh release upload "$TAG" "$RUNNER_TEMP"/assets/* --clobber
if [[ "$DRY_RUN" == false ]]; then
  gh release edit "$TAG" --draft=false
fi
