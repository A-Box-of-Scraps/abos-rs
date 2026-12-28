"""Resolve the ABOS Dylint library next to this release's script."""

import hashlib
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

REPOSITORY = "A-Box-of-Scraps/abos-rs"


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def asset_name(library: str) -> str:
    # GitHub can normalize punctuation in asset names. Dylint requires a literal @.
    return library.replace("@", "-")


def resolve(directory: Path, tag: str, checksums: dict[str, str]) -> Path:
    host = subprocess.check_output(["rustc", "--print", "host-tuple"], text=True).strip()
    name = next((name for name in checksums if f"-{host}." in name), None)
    if name is None:
        raise ValueError(f"No ABOS lint binary for {host} in {tag}. Use the Git installation instead.")

    library = directory / name
    if library.is_file() and digest(library) == checksums[name]:
        return library

    # Only expose complete, verified downloads, including when two tasks run concurrently.
    with TemporaryDirectory(dir=directory) as temp:
        download = Path(temp) / name
        _ = subprocess.run(
            [
                "gh",
                "release",
                "download",
                tag,
                "--repo",
                REPOSITORY,
                "--pattern",
                asset_name(name),
                "--output",
                str(download),
            ],
            check=True,
            stdout=sys.stderr,
        )
        if digest(download) != checksums[name]:
            raise ValueError(f"SHA-256 mismatch for {name} in {tag}")
        _ = download.replace(library)
    return library


def main(tag: str, checksums: dict[str, str]) -> None:
    try:
        print(resolve(Path(__file__).resolve().parent, tag, checksums))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"abos-lints: {error}") from error
