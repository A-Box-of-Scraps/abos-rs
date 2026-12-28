"""Exercise release preparation and the generated consumer script without a network."""

import io
import runpy
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import abos_lints, release_lints

NIGHTLY = "nightly-2026-12-28"
TAG = "lints-v1.2.3"


class ChangelogTests(unittest.TestCase):
    def test_move_only_unreleased_content(self) -> None:
        start = "# Changelog\n\n## [Unreleased]\n\n"
        changes = "### Added\n\n- A rule.\n\n### Fixed\n\n- A bug."
        history = "\n\n## [1.2.2] - 2026-01-01\n\nOlder changes.\n"
        updated, notes = release_lints.release_notes(start + changes + history, "1.2.3", "2026-12-30")
        self.assertEqual(updated, start + "## [1.2.3] - 2026-12-30\n\n" + changes + history)
        self.assertEqual(notes, changes)

    def test_reject_invalid_sections(self) -> None:
        for changelog in (
            "## Changes",
            "## [Unreleased]\n\n## [Unreleased]\n- Duplicate",
            "## [Unreleased]\n\n## [0.1.0] - 2026-01-01\n- Older",
            "## [Unreleased]\n- New\n\n## [1.2.3] - 2026-01-01\n- Existing",
        ):
            with self.subTest(changelog=changelog), self.assertRaises(ValueError):
                _ = release_lints.release_notes(changelog, "1.2.3", "2026-12-30")

    def test_reject_invalid_versions(self) -> None:
        for version in ("01.2.3", "1.2", "v1.2.3", "1.2.3\n"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                _ = release_lints.release_notes("## [Unreleased]\n- New", version, "2026-12-30")


class ReleaseTests(unittest.TestCase):
    def test_resolver_downloads_once_per_host_and_repairs_corrupt_cache(self) -> None:
        with TemporaryDirectory() as temp:
            root = Path(temp)
            assets = root / "assets"
            for host in release_lints.RUNNERS:
                name = release_lints.library_name(host, NIGHTLY)
                _ = (root / name).write_bytes(host.encode())
            release_lints.package(root, assets, TAG, NIGHTLY)
            script = assets / "abos-lints.py"
            sums = (assets / "SHA256SUMS").read_text().splitlines()
            self.assertEqual(len(sums), 7)
            for line in sums:
                checksum, asset = line.split("  ")
                self.assertEqual(abos_lints.digest(assets / asset), checksum)

            def download(args: list[str], check: bool, **_kwargs: object) -> None:
                self.assertTrue(check)
                self.assertEqual(args[:6], ["gh", "release", "download", TAG, "--repo", abos_lints.REPOSITORY])
                source = assets / args[args.index("--pattern") + 1]
                target = Path(args[args.index("--output") + 1])
                _ = target.write_bytes(source.read_bytes())

            for host in release_lints.RUNNERS:
                with (
                    self.subTest(host=host),
                    patch("subprocess.check_output", return_value=f"{host}\n"),
                    patch("subprocess.run", side_effect=download) as gh,
                    redirect_stdout(io.StringIO()) as output,
                ):
                    library = assets / release_lints.library_name(host, NIGHTLY)
                    _ = runpy.run_path(str(script), run_name="__main__")
                    _ = runpy.run_path(str(script), run_name="__main__")
                    self.assertEqual(gh.call_count, 1)
                    _ = library.write_bytes(b"corrupt")
                    _ = runpy.run_path(str(script), run_name="__main__")
                    self.assertEqual(gh.call_count, 2)
                    self.assertEqual(library.read_bytes(), host.encode())
                    self.assertEqual(output.getvalue(), f"{library.resolve()}\n" * 3)

    def test_missing_target_fails_packaging(self) -> None:
        with TemporaryDirectory() as temp, self.assertRaises(FileNotFoundError):
            release_lints.package(Path(temp), Path(temp) / "assets", TAG, NIGHTLY)

    def test_invalid_download_is_not_cached(self) -> None:
        def corrupt(args: list[str], check: bool, **_kwargs: object) -> None:
            self.assertTrue(check)
            _ = Path(args[-1]).write_bytes(b"corrupt")

        host = "aarch64-pc-windows-msvc"
        name = f"abos_rust_rules@{NIGHTLY}-{host}.dll"
        with (
            TemporaryDirectory() as temp,
            patch("subprocess.check_output", return_value=host),
            patch("subprocess.run", side_effect=corrupt),
        ):
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                _ = abos_lints.resolve(Path(temp), TAG, {name: "0" * 64})
            self.assertEqual(list(Path(temp).iterdir()), [])

    def test_unsupported_host_does_not_download(self) -> None:
        with (
            patch("subprocess.check_output", return_value="x86_64-unknown-linux-musl"),
            patch("subprocess.run") as gh,
            self.assertRaisesRegex(ValueError, "Git installation"),
        ):
            _ = abos_lints.resolve(Path(), TAG, {})
        gh.assert_not_called()
