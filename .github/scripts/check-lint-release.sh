#!/usr/bin/env bash
set -euo pipefail

if git show-ref --verify --quiet "refs/tags/$TAG" || gh release view "$TAG" >/dev/null 2>&1; then
  echo "::error::$TAG already exists. Bump the lint package version."
  exit 1
fi
