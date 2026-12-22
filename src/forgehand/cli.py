"""Read-only discovery. Never invoke a discovered tool or run project code."""

import argparse
import json
import platform
import shutil
import sys
from importlib.metadata import version
from pathlib import Path

from .completion import SCRIPTS
from .context import ContextError, context, render_context

TOOLS = ("git", "godot", "xcodebuild", "adb", "gradle", "java", "node")
MARKERS = {
    "pyproject.toml": "python",
    "project.godot": "godot",
    "package.json": "node",
    "pom.xml": "maven",
    "build.gradle": "gradle",
    "build.gradle.kts": "gradle",
    "settings.gradle": "gradle",
    "settings.gradle.kts": "gradle",
    "Package.swift": "swift",
}


def doctor() -> dict:
    return {
        "os": platform.system(),
        "python": platform.python_version(),
        "tools": {name: shutil.which(name) is not None for name in TOOLS},
    }


def inspect(root: Path) -> dict:
    markers = {}
    for entry in root.iterdir():
        if entry.is_symlink():
            continue
        if entry.name in MARKERS and entry.is_file():
            markers[entry.name] = MARKERS[entry.name]
        elif entry.suffix in (".xcodeproj", ".xcworkspace") and entry.is_dir():
            markers[entry.suffix] = "xcode"
    return {"markers": dict(sorted(markers.items()))}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="forgehand", description=__doc__)
    parser.add_argument("--version", action="version", version=f"ForgeHand {version('forgehand')}")
    commands = parser.add_subparsers(dest="command", required=True)
    env = commands.add_parser("doctor", help="Check optional tools on PATH")
    project = commands.add_parser("inspect", help="Detect top-level project markers")
    summary = commands.add_parser("context", help="Describe a Godot or Xcode project")
    summary.add_argument("--platform", choices=("godot", "ios"), help="Select a context adapter")
    views = summary.add_mutually_exclusive_group()
    views.add_argument("--modules", action="store_const", const="modules", dest="view",
                       help="Read Xcode targets and target-level configurations")
    views.add_argument("--tests", action="store_const", const="tests", dest="view",
                       help="List Xcode test targets, shared schemes and plans")
    views.add_argument("--dependencies", action="store_const", const="dependencies", dest="view",
                       help="Read lockfiles and package product references")
    views.add_argument("--architecture", action="store_const", const="architecture", dest="view",
                       help="Map declared Xcode relationships")
    for probe in (project, summary):
        probe.add_argument("directory", type=Path, default=Path("."),
                           nargs="?", help="Project root (default: current directory)")
    completion = commands.add_parser("completion", help="Print a shell completion script")
    completion.add_argument("shell", choices=tuple(SCRIPTS))
    for subcommand in (env, project, summary):
        subcommand.add_argument("--json", action="store_true", help="Print a JSON report")

    args = parser.parse_args(argv)
    if args.command == "completion":
        print(SCRIPTS[args.shell])
        return 0

    report = {"schema_version": 1, "command": args.command}
    if args.command == "doctor":
        report.update(doctor())
    elif args.command == "context":
        try:
            report.update(context(args.directory, args.platform, args.view))
        except ContextError as exc:
            if args.json:
                print(json.dumps({**report, "error": str(exc)}))
            else:
                print(f"ForgeHand: {exc.message}", file=sys.stderr)
            return 1
    else:
        try:
            report.update(inspect(args.directory))
        except OSError:
            report["error"] = "unreadable_directory"
            if args.json:
                print(json.dumps(report))
            else:
                print("ForgeHand: cannot read directory", file=sys.stderr)
            return 1

    if args.json:
        print(json.dumps(report))
    elif args.command == "doctor":
        print(f"{report['os']} · Python {report['python']}")
        for name, found in report["tools"].items():
            print(f"{name:12} {'found' if found else 'missing'}")
    elif args.command == "context":
        print(render_context(report))
    elif report["markers"]:
        for marker, kind in report["markers"].items():
            print(f"{kind:10} {marker}")
    else:
        print("No recognized project markers at this level.")
    return 0
