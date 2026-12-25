#!/usr/bin/env python3
"""Call ForgeHand's JSON inspect command from Python without invoking a shell.

Manual check (from a trusted checkout with ForgeHand installed):
    python examples/inspect_from_python.py /path/to/a/project
    python examples/inspect_from_python.py "/tmp/project with spaces"

To exercise the outcomes, create temporary directories:
    python -c "from pathlib import Path; import tempfile; p=Path(tempfile.mkdtemp()); (p/'project.godot').touch(); print(p)"
    python -c "from pathlib import Path; import tempfile; p=Path(tempfile.mkdtemp()); print(p)"
The first directory reports a Godot marker; the second is a valid project
with an empty markers object. For an unreadable-directory check, use a
nonexistent child path (portable even when running with elevated privileges).
For a usage-error check, temporarily set FORGEHAND_BIN to a harmless executable
that exits 2 and writes a non-JSON usage message to stderr.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
DEFAULT_TIMEOUT_SECONDS = 10


class ForgeHandCallError(RuntimeError):
    """A safe, user-facing error that does not include private directory paths."""


def inspect_directory(
    directory: Path,
    *,
    executable: str = "forgehand",
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Return a validated inspect report or raise a classified error."""
    try:
        completed = subprocess.run(
            [executable, "inspect", str(directory), "--json"],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            shell=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ForgeHandCallError("ForgeHand inspect timed out.") from exc
    except OSError as exc:
        raise ForgeHandCallError("Could not start the ForgeHand executable.") from exc

    # Exit 1 is a structured inspect failure; validate its JSON before using it.
    if completed.returncode == 1:
        report = _decode_report(completed.stdout)
        _validate_envelope(report)
        if report.get("error") == "unreadable_directory":
            raise ForgeHandCallError("ForgeHand could not read the requested directory.")
        raise ForgeHandCallError("ForgeHand inspect failed with an unrecognized error.")

    # argparse usage errors intentionally remain plain text on stderr (exit 2).
    if completed.returncode == 2:
        raise ForgeHandCallError("ForgeHand rejected the command arguments (usage error).")

    if completed.returncode != 0:
        raise ForgeHandCallError(
            f"ForgeHand inspect exited with unexpected status {completed.returncode}."
        )

    report = _decode_report(completed.stdout)
    _validate_envelope(report)
    markers = report.get("markers")
    if not isinstance(markers, dict) or not all(
        isinstance(key, str) and isinstance(value, str)
        for key, value in markers.items()
    ):
        raise ForgeHandCallError("ForgeHand returned an invalid markers object.")
    return report


def _decode_report(stdout: str) -> dict[str, Any]:
    try:
        value = json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise ForgeHandCallError("ForgeHand did not return valid JSON.") from exc
    if not isinstance(value, dict):
        raise ForgeHandCallError("ForgeHand returned an unexpected JSON value.")
    return value


def _validate_envelope(report: dict[str, Any]) -> None:
    if report.get("schema_version") != SCHEMA_VERSION:
        raise ForgeHandCallError("Unsupported ForgeHand JSON schema version.")
    if report.get("command") != "inspect":
        raise ForgeHandCallError("ForgeHand returned a report for an unexpected command.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Project directory to inspect")
    args = parser.parse_args(argv)

    executable = os.environ.get("FORGEHAND_BIN", "forgehand")
    try:
        report = inspect_directory(args.directory, executable=executable)
    except ForgeHandCallError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    markers = report["markers"]
    if markers:
        for marker, kind in sorted(markers.items()):
            print(f"{kind}: {marker}")
    else:
        print("No recognized project markers (valid empty result).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
