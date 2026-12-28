# Dylint Lint Rules

A Box of Scraps's lint rules shared across projects.

## Installation

Replace `lints-v0.0.0` in the examples with a tag from
[GitHub Releases](https://github.com/A-Box-of-Scraps/abos-rs/releases).

### Prebuilt binaries (recommended)

Prebuilt binaries support x86_64 and ARM64 on Linux (GNU, built on Ubuntu 24.04), macOS and Windows (MSVC). The library
must match the **host** running Rust, even when cross-compiling.

Install `cargo-dylint` (tested with 6.7.0), Python 3.11 or newer (as `python`) and the authenticated GitHub CLI (`gh`).
Replace `nightly-YYYY-MM-DD` with the Rust toolchain listed in the same release's notes:

```sh
rustup toolchain install nightly-YYYY-MM-DD --profile minimal --component rustc-dev,llvm-tools-preview
```

Add `.dylint/` to your workspace's `.gitignore` and merge these tasks into your root `mise.toml`:

```toml
[vars]
abos_lints = "lints-v0.0.0"
abos_dir = ".dylint/{{ vars.abos_lints }}"
abos_script = "{{ vars.abos_dir }}/abos-lints.py"

[tasks."install:abos-lints"]
skip_if = "{{ vars.abos_script is file }}"
run = """
gh release download {{ vars.abos_lints }} --repo A-Box-of-Scraps/abos-rs \
    --pattern abos-lints.py --dir {{ vars.abos_dir }}
"""

[tasks."lint:dylint"]
depends = ["install:abos-lints"]
env.DYLINT_RUSTFLAGS = "-D warnings"
run = """
cargo dylint --all --lib-path "{{ exec(command='python ' ~ vars.abos_script) }}" \
    --workspace -- --all-targets --all-features --locked
"""
```

Run `mise run lint:dylint`. The first run downloads the release's Python resolver. It uses `rustc --print host-tuple` to
choose a library, checks its SHA-256 digest against the one embedded in the script and prints the local path. It does
not install tools or invoke Dylint. Subsequent runs reuse the verified binary. To upgrade, change `abos_lints` and
install the new release's nightly if it changed.

Without mise, download `abos-lints.py` from the chosen release into `.dylint/` and run `python .dylint/abos-lints.py`.
Pass its output to `cargo dylint --lib-path`. The resolver restores the `@` separator that Dylint expects in local
library filenames.

Keep other libraries in `[workspace.metadata.dylint]`: `--all` loads those alongside the explicit `--lib-path`. Remove
any Git entry for these same ABOS rules to avoid building and loading them twice. You do not need `dylint-link` for the
prebuilt library.

In GitHub Actions, set `GH_TOKEN` to a token with read access to the release. Cache `.dylint/` by release and host.
Dylint can still build its driver on the first run. Cache `~/.dylint_drivers` by host, nightly and Dylint version.

### From Git

Use this option to build from source on another platform or to try unreleased changes. Install Dylint and its linker:

```sh
cargo install cargo-dylint dylint-link
```

Append the library to your workspace's root `Cargo.toml`:

```toml
[workspace.metadata.dylint]
libraries = [
  { git = "https://github.com/A-Box-of-Scraps/abos-rs.git", pattern = "lints/rules", tag = "lints-v0.0.0" },
]
```

Replace `tag` with `rev = "<commit-sha>"` to pin a specific commit, or omit it to follow the default branch. Run `cargo
dylint --all` from the workspace root.

## Select a single rule

The library contains all the rules. To report only `no_magic_numbers` from this library, set `env.DYLINT_RUSTFLAGS = "-A
abos_rules -W no_magic_numbers"` in the mise task above instead of `-D warnings`. If you run Dylint directly, add the
following to your workspace's `.cargo/config.toml`:

```toml
[env]
DYLINT_RUSTFLAGS = "-A abos_rules -W no_magic_numbers"
```

Keep the flags in this order: `-A abos_rules` silences the group, then `-W no_magic_numbers` enables warnings for that
rule. Use `-D` instead of `-W` to make violations errors, or replace `no_magic_numbers` with another name from the
[rule list](rules/docs/README.md). Run the lint command for your installation method.

## Dylint Lints

Browse the [table of contents](rules/docs/README.md) for examples and configuration options.

## Changelog

See the [changelog](CHANGELOG.md) for all notable changes.

## License

Licensed under the [MIT License](LICENSE) by A Box of Scraps.
