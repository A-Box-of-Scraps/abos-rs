#!/usr/bin/env bash
set -euo pipefail

cd lints
cargo build --release --locked
mkdir -p dist
cp target/release/*abos_rust_rules@*.* dist/
cargo dylint list --no-metadata --lib-path dist/* | grep -w no_magic_numbers
