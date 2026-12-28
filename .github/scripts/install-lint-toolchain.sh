#!/usr/bin/env bash
set -euo pipefail

cd lints
rustup set default-host "$HOST"
rustup toolchain install
test "$(rustc --print host-tuple)" = "$HOST"
