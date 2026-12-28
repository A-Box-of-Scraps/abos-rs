#!/usr/bin/env bash
set -euo pipefail

if draft=$(gh release view "$TAG" --json isDraft --jq .isDraft); then
  test "$draft" = true
else
  gh release create "$TAG" --verify-tag --draft --title "$TAG" --notes-file "$RUNNER_TEMP/plan/notes.md"
fi
gh release upload "$TAG" "$RUNNER_TEMP"/assets/* --clobber
gh release edit "$TAG" --draft=false
