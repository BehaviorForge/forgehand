"""Shared, bounded metadata access for trusted roots and untrusted contents."""

import os
from pathlib import Path
import stat

DOCUMENTS = ("AGENTS.md", "README.md", "COMMANDS.md")
GUIDES = ("ARCHITECTURE.md", "GAME_DESIGN.md", "TESTING.md", "DECISIONS.md", "ROADMAP.md")


class ContextError(Exception):
    """A stable error code safe to include in a report."""

    def __init__(self, code: str, message: str = ""):
        super().__init__(code)
        self.message = message or f"cannot read project.godot ({code})"


def read_text(path: Path, limit: int) -> str:
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ContextError("not_regular_project")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags | getattr(os, "O_BINARY", 0))
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ContextError("not_regular_project")
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ContextError("project_too_large")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ContextError("invalid_project_encoding") from None


def present(path: Path, check) -> bool:
    try:
        return check(path.lstat().st_mode)
    except OSError:
        return False


def documents(root: Path) -> list[str]:
    docs = [name for name in DOCUMENTS if present(root / name, stat.S_ISREG)]
    if present(root / "docs", stat.S_ISDIR):
        docs.extend(f"docs/{name}" for name in GUIDES
                    if present(root / "docs" / name, stat.S_ISREG))
    return docs


def child_directory(base: Path, *parts: str) -> Path | None:
    """Check each fixed component without traversing directory symlinks."""
    for part in parts:
        base = base / part
        if not present(base, stat.S_ISDIR):
            return None
    return base


def matching(directory: Path, suffix: str, warnings: list, limit=64) -> list[Path]:
    found = []
    try:
        for path in directory.iterdir():
            if (path.suffix == suffix and path.name.isprintable()
                    and present(path, stat.S_ISREG)):
                found.append(path)
                if len(found) > limit:
                    warnings.append(f"Too many {suffix} files in one directory")
                    return []
    except OSError:
        warnings.append(f"Cannot list {suffix} files")
        return []
    return sorted(found)
