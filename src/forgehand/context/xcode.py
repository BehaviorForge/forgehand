"""Discover top-level Xcode containers and dependency markers."""

from pathlib import Path
import stat

from . import architecture, dependencies, pbx, schemes
from .common import ContextError, documents, present, read_text

DIRECTORIES = ("Sources", "App", "Features", "Modules", "Resources", "Tests", "UITests")
MARKERS = ("Package.swift", "Package.resolved", "Podfile", "Podfile.lock")


def context(root: Path, view: str | None = None) -> dict:
    projects, workspaces = [], []
    try:
        for path in root.iterdir():
            if path.suffix not in (".xcodeproj", ".xcworkspace"):
                continue
            if not path.name.isprintable() or not present(path, stat.S_ISDIR):
                continue
            group = projects if path.suffix == ".xcodeproj" else workspaces
            group.append(path.name)
            if len(projects) + len(workspaces) > 64:
                raise ContextError("too_many_projects", "select a smaller Xcode directory")
    except FileNotFoundError:
        raise ContextError("project_not_found", "no project at this path") from None
    except OSError:
        raise ContextError("unreadable_project", "cannot read project directory") from None
    markers = [name for name in MARKERS if present(root / name, stat.S_ISREG)]
    if not (projects or workspaces or markers):
        raise ContextError("project_not_found", "no project.godot or Xcode markers here")
    report = {
        "engine": "xcode",
        "projects": sorted(projects),
        "workspaces": sorted(workspaces),
        "dependency_files": markers,
        "directories": [name for name in DIRECTORIES if present(root / name, stat.S_ISDIR)],
        "docs": documents(root),
    }
    if view:
        details = {**report, "warnings": []}
        modules(root, details, packages=view in ("dependencies", "architecture"))
        if view == "modules":
            report["modules"] = details["modules"]
        if view in ("dependencies", "architecture"):
            dependencies.collect(root, details)
            locks = details["locked_dependencies"]
            if view == "architecture":
                report["lockfile_counts"] = {path: len(pins) for path, pins in locks.items()}
            else:
                report["locked_dependencies"] = locks
                report["local_packages"] = details["local_packages"]
                report["package_products"] = details["package_products"]
        if view in ("tests", "architecture"):
            references = schemes.collect(root, details)
            if view == "tests":
                for field in ("test_targets", "schemes", "test_plans"):
                    report[field] = details[field]
            else:
                report["architecture"] = architecture.build(details, references)
        report["warnings"] = details["warnings"]
    return report


def render_context(report: dict) -> str:
    lines = ["Xcode context"]
    for field in ("workspaces", "projects", "dependency_files", "directories", "docs"):
        label = field.replace("_", " ").capitalize()
        lines.append(f"{label}: " + (", ".join(report[field]) or "none detected"))
    if "architecture" in report:
        lines.extend(architecture.lines(report["architecture"]))
        for file, count in report["lockfile_counts"].items():
            lines.append(f"{file}: {count} locked entries (see --dependencies)")
    if "modules" in report:
        lines.extend(module_lines(report))
    if "locked_dependencies" in report:
        lines.extend(dependencies.lines(report))
    if "schemes" in report:
        lines.extend(schemes.lines(report))
    lines.extend(f"Warning: {item}" for item in report.get("warnings", []))
    return "\n".join(lines)


def modules(root, report, packages):
    if packages:
        report["package_products"] = {}
        report["local_packages"] = {}
    report["modules"] = {}
    for project in report["projects"]:
        file = root / project / "project.pbxproj"
        try:
            targets, products, local = pbx.metadata(read_text(file, 4 * 1024 * 1024), packages)
            report["modules"][project] = targets
            if packages:
                report["package_products"][project] = products
                report["local_packages"][project] = local
        except (ContextError, OSError, ValueError, KeyError, TypeError, AttributeError):
            report["warnings"].append(f"Cannot read targets in {project}")


def module_lines(report):
    for project, targets in report["modules"].items():
        yield f"Targets in {project}:"
        for target in targets:
            deps = ", ".join(target["depends_on"])
            suffix = f" -> {deps}" if deps else ""
            yield f"  {target['name']} ({target['type']}){suffix}"
            for config in target["configurations"]:
                yield (f"    {config['name'] or '?'}: iOS {config['ios'] or '?'}"
                       f", Swift {config['swift'] or '?'}")
