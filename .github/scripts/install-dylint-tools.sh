#!/usr/bin/env bash
set -euo pipefail

cd "$RUNNER_TEMP"
rustup toolchain install stable --profile minimal
cargo +stable install --locked "cargo-dylint@$CARGO_DYLINT" "dylint-link@$DYLINT_LINK"
