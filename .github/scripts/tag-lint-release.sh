#!/usr/bin/env bash
set -euo pipefail

cp "$RUNNER_TEMP/plan/CHANGELOG.md" lints/CHANGELOG.md
git add lints/CHANGELOG.md
if git show-ref --verify --quiet "refs/tags/$TAG"; then
  # A retry may resume after the push, but never release a different tree.
  test "$(git rev-parse "refs/tags/$TAG^")" = "$GITHUB_SHA"
  test "$(git rev-parse "refs/tags/$TAG^{tree}")" = "$(git write-tree)"
else
  git config user.name "github-actions[bot]"
  git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
  git commit -m "chore(release): $TAG"
  git tag -a "$TAG" -m "$TAG"
  git push --atomic origin "HEAD:$GITHUB_REF" "refs/tags/$TAG"
fi
