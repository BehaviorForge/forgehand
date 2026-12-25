"""Choose an adapter without running any project tools."""

from pathlib import Path

from . import godot, xcode
from .common import ContextError


def context(root: Path, platform: str | None = None, view: str | None = None) -> dict:
    if view and platform == "godot":
        raise ContextError("unsupported_view", "this view requires an Xcode project")
    if platform == "godot":
        return godot.context(root)
    if platform is None and not view:
        try:
            (root / "project.godot").lstat()
        except FileNotFoundError:
            pass
        except OSError:
            raise ContextError("unreadable_project") from None
        else:
            return godot.context(root)
    return xcode.context(root, view)


def render_context(report: dict) -> str:
    adapter = godot if report["engine"] == "godot" else xcode
    return adapter.render_context(report)
