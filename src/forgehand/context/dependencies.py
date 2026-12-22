"""Read lockfile names and versions. Do not evaluate manifests or expose URLs."""

import json
from pathlib import Path
import re
import stat

from .common import ContextError, child_directory, present, read_text

LIMIT = 1024 * 1024
NAME = re.compile(r"[A-Za-z0-9_.+-]{1,160}")
VERSION = re.compile(r"[0-9][A-Za-z0-9_.+-]{0,79}")


def swift_pins(text):
    data = json.loads(text)
    if data["version"] == 1:
        pins = data["object"]["pins"]
        key = "package"
    elif data["version"] in (2, 3):
        pins = data["pins"]
        key = "identity"
    else:
        raise ValueError
    if not isinstance(pins, list) or len(pins) > 1024:
        raise ValueError
    result = []
    for pin in pins:
        name = pin[key]
        version = pin["state"].get("version")
        if not NAME.fullmatch(name):
            raise ValueError
        result.append({"name": name, "version": version if VERSION.fullmatch(version or "") else None})
    return sorted(result, key=lambda pin: pin["name"])


def pods(text):
    # Only the top-level entries under PODS. Never load arbitrary YAML.
    result = {}
    in_pods = False
    for line in text.splitlines():
        if not in_pods:
            in_pods = line.strip() == "PODS:"
        elif line and not line.startswith(" "):
            break
        elif line.startswith("  - "):
            match = re.fullmatch(r"  - ([A-Za-z0-9_.+/-]{1,160}) \(([0-9][\w.+-]{0,79})\):?", line)
            if not match or len(result) >= 1024:
                raise ValueError
            result[match[1]] = match[2]
    if not in_pods and not text.startswith("PODS: []"):
        raise ValueError
    return [{"name": name, "version": result[name]} for name in sorted(result)]


def _locks(root: Path, report):
    yield root / "Podfile.lock", pods
    yield root / "Package.resolved", swift_pins
    workspaces = [(name,) for name in report["workspaces"]]
    workspaces.extend((name, "project.xcworkspace") for name in report["projects"])
    for parts in workspaces:
        folder = child_directory(root, *parts, "xcshareddata", "swiftpm")
        if folder:
            yield folder / "Package.resolved", swift_pins


def collect(root: Path, report: dict):
    locks = report["locked_dependencies"] = {}
    for file, reader in _locks(root, report):
        if not present(file, stat.S_ISREG):
            continue
        path = file.relative_to(root).as_posix()
        try:
            locks[path] = reader(read_text(file, LIMIT))
        except (ContextError, OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
            report["warnings"].append(f"Cannot read dependencies in {path}")


def lines(report):
    for path, pins in report["locked_dependencies"].items():
        yield f"Locked in {path}:"
        for pin in pins:
            yield f"  {pin['name']} {pin['version'] or '?'}"
    for project, products in report["package_products"].items():
        for target, names in products.items():
            yield f"{project} / {target} -> {', '.join(names)}"
    for project, packages in report["local_packages"].items():
        if packages:
            yield f"Local packages in {project}: {', '.join(packages)}"
    if not report["locked_dependencies"]:
        yield "No supported lockfile data detected."
