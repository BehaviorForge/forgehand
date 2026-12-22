"""Read shared schemes and root test plans without following references."""

import json
from pathlib import Path
import xml.etree.ElementTree as ET

from .common import ContextError, child_directory, matching, read_text
from .pbx import label

LIMIT = 512 * 1024


def _scheme(file: Path) -> dict:
    text = read_text(file, LIMIT)
    if "<!DOCTYPE" in text or "\x00" in text:
        raise ValueError
    xml = ET.fromstring(text)
    if xml.tag != "Scheme":
        raise ValueError

    def names(pattern):
        return sorted({name for node in xml.findall(pattern)
                       if (name := label(node.get("BlueprintName")))})

    plans = set()
    for node in xml.findall("./TestAction/TestPlans/TestPlanReference"):
        ref = node.get("reference", "").removeprefix("container:")
        name = label(ref.rsplit("/", 1)[-1])
        if name and name.endswith(".xctestplan"):
            plans.add(name)
    return {
        "build": names("./BuildAction/BuildActionEntries/BuildActionEntry/BuildableReference"),
        "tests": names("./TestAction/Testables/TestableReference/BuildableReference"),
        "plans": sorted(plans),
    }


def _plan(file: Path) -> list[str]:
    plan = json.loads(read_text(file, LIMIT))
    targets = plan["testTargets"]
    if not isinstance(targets, list):
        raise ValueError
    return sorted({name for item in targets if (name := label(item["target"]["name"]))})


def collect(root: Path, report: dict) -> None:
    warnings = report["warnings"]
    report["test_targets"] = {
        project: [t["name"] for t in items if t["type"] in ("unit-tests", "ui-tests")]
        for project, items in report["modules"].items()
    }
    schemes = report["schemes"] = {}
    plans = report["test_plans"] = {}
    remaining = 128
    for container in report["projects"] + report["workspaces"]:
        folder = child_directory(root, container, "xcshareddata", "xcschemes")
        if folder is None:
            continue
        for file in matching(folder, ".xcscheme", warnings):
            if not remaining:
                warnings.append("Shared scheme limit reached")
                return
            remaining -= 1
            path = file.relative_to(root).as_posix()
            try:
                schemes[path] = _scheme(file)
            except (ContextError, OSError, ValueError, ET.ParseError):
                warnings.append(f"Cannot read scheme {path}")
    for file in matching(root, ".xctestplan", warnings):
        try:
            plans[file.name] = _plan(file)
        except (ContextError, OSError, ValueError, KeyError, TypeError, RecursionError):
            warnings.append(f"Cannot read plan {file.name}")


def lines(report):
    for project, names in report["test_targets"].items():
        yield f"Test targets in {project}: {', '.join(names) or 'none detected'}"
    for path, refs in report["schemes"].items():
        yield f"Shared scheme: {path}"
        for kind, names in refs.items():
            if names:
                yield f"  {kind}: {', '.join(names)}"
    for plan, names in report["test_plans"].items():
        yield f"Plan {plan}: {', '.join(names) or 'none detected'}"
