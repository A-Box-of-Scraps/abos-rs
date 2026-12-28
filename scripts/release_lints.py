"""Prepare the lint changelog and assemble verified, host-specific release assets."""

import json
import os
import re
import shutil
import sys
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from textwrap import dedent
from typing import cast

from scripts import abos_lints

RUNNERS = {
    # Keep both Linux builds on the same glibc baseline when ubuntu-latest moves.
    "x86_64-unknown-linux-gnu": "ubuntu-24.04",
    "aarch64-unknown-linux-gnu": "ubuntu-24.04-arm",
    "x86_64-apple-darwin": "macos-26-intel",
    "aarch64-apple-darwin": "macos-26",
    "x86_64-pc-windows-msvc": "windows-2025",
    "aarch64-pc-windows-msvc": "windows-11-arm",
}


def release_notes(changelog: str, version: str, date: str, *, dry_run: bool = False) -> tuple[str, str]:
    number = r"(?:0|[1-9][0-9]*)"
    if not re.fullmatch(rf"{number}\.{number}\.{number}", version):
        raise ValueError(f"Expected a stable X.Y.Z version, got {version}")
    heading = "## [Unreleased]"
    matches = list(re.finditer(r"^## \[Unreleased\]$", changelog, re.MULTILINE))
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one {heading} heading")

    end = matches[0].end()
    notes = re.split(r"^## ", changelog[end:], maxsplit=1, flags=re.MULTILINE)[0].strip()
    if dry_run:
        return changelog, notes or "No unreleased changes."
    if re.search(rf"^## \[{re.escape(version)}\](?:\s|$)", changelog, re.MULTILINE):
        raise ValueError(f"Changelog already contains {version}")
    if not notes:
        raise ValueError("No unreleased changes")
    updated = changelog[:end] + f"\n\n## [{version}] - {date}" + changelog[end:]
    return updated, notes


def prepare(plan: Path, version: str, nightly: str) -> None:
    date = datetime.now(UTC).date().isoformat()
    changelog = Path("lints/CHANGELOG.md").read_text(encoding="utf-8")
    dry_run = os.environ.get("DRY_RUN") == "true"
    tag = f"lints-v{version}"
    if dry_run:
        tag += f"-dry-run.{os.environ['GITHUB_RUN_ID']}"
    updated, notes = release_notes(changelog, version, date, dry_run=dry_run)
    targets = "\n".join(f"- `{host}`" for host in RUNNERS)
    plan.mkdir()
    if not dry_run:
        _ = (plan / "CHANGELOG.md").write_text(updated, encoding="utf-8")
    _ = (plan / "notes.md").write_text(f"{notes}\n\n### Rust toolchain: `{nightly}`\n\n{targets}\n", encoding="utf-8")

    matrix = [{"host": host, "runner": runner} for host, runner in RUNNERS.items()]
    tools = cast(dict[str, dict[str, str]], tomllib.loads(Path("mise.toml").read_text(encoding="utf-8"))["tools"])
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        print(f"tag={tag}", file=output)
        print(f"matrix={json.dumps(matrix)}", file=output)
        for tool in ("cargo-dylint", "dylint-link"):
            print(f"{tool}={tools[tool]['version']}", file=output)


def library_name(host: str, nightly: str) -> str:
    name = f"abos_rust_rules@{nightly}-{host}"
    if host.endswith("windows-msvc"):
        return f"{name}.dll"
    suffix = "dylib" if host.endswith("apple-darwin") else "so"
    return f"lib{name}.{suffix}"


def package(libraries: Path, assets: Path, tag: str, nightly: str) -> None:
    assets.mkdir()
    checksums: dict[str, str] = {}
    for host in RUNNERS:
        name = library_name(host, nightly)
        asset = assets / abos_lints.asset_name(name)
        _ = shutil.copyfile(libraries / name, asset)
        checksums[name] = abos_lints.digest(asset)

    # Embed the release identity and trusted digests so cached runs need no GitHub request.
    source = Path(abos_lints.__file__).read_text(encoding="utf-8")
    entry = dedent(
        """

        CHECKSUMS = {checksums}

        if __name__ == "__main__":
            main({tag!r}, CHECKSUMS)
        """
    ).format(checksums=json.dumps(checksums, indent=4), tag=tag)
    _ = (assets / "abos-lints.py").write_text(source + entry, encoding="utf-8")
    sums = "".join(f"{abos_lints.digest(path)}  {path.name}\n" for path in sorted(assets.iterdir()))
    _ = (assets / "SHA256SUMS").write_text(sums, encoding="utf-8")


def main() -> None:
    package_info = tomllib.loads(Path("lints/rules/Cargo.toml").read_text(encoding="utf-8"))
    version = cast(str, package_info["package"]["version"])
    rust = tomllib.loads(Path("lints/rust-toolchain.toml").read_text(encoding="utf-8"))
    nightly = cast(str, rust["toolchain"]["channel"])
    directory = Path(os.environ["RUNNER_TEMP"])
    if sys.argv[1] == "prepare":
        prepare(directory / "plan", version, nightly)
    elif sys.argv[1] == "package":
        package(directory / "libraries", directory / "assets", os.environ["TAG"], nightly)
    else:
        raise SystemExit("Expected prepare or package")


if __name__ == "__main__":
    main()
