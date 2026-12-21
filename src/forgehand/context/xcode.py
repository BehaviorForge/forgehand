"""Discover top-level Xcode containers and dependency markers."""

from pathlib import Path
import stat

from .common import ContextError, documents, present

DIRECTORIES = ("Sources", "App", "Features", "Modules", "Resources", "Tests", "UITests")
MARKERS = ("Package.swift", "Package.resolved", "Podfile", "Podfile.lock")


def context(root: Path) -> dict:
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
    return {
        "engine": "xcode",
        "projects": sorted(projects),
        "workspaces": sorted(workspaces),
        "dependency_files": markers,
        "directories": [name for name in DIRECTORIES if present(root / name, stat.S_ISDIR)],
        "docs": documents(root),
    }


def render_context(report: dict) -> str:
    lines = ["Xcode context"]
    for field in ("workspaces", "projects", "dependency_files", "directories", "docs"):
        label = field.replace("_", " ").capitalize()
        lines.append(f"{label}: " + (", ".join(report[field]) or "none detected"))
    return "\n".join(lines)
