"""Read selected Godot declarations without resolving resources or running Godot."""

import json
import os
from pathlib import Path
import re
import stat

MAX_BYTES = 1024 * 1024
DIRECTORIES = ("scenes", "scripts", "resources", "addons", "tests", "tools", "locales")
DOCUMENTS = ("AGENTS.md", "README.md", "COMMANDS.md")
GUIDES = ("ARCHITECTURE.md", "GAME_DESIGN.md", "TESTING.md", "DECISIONS.md", "ROADMAP.md")


class ContextError(Exception):
    """A stable error code safe to include in a report."""


def _read_project(path: Path) -> str:
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ContextError("not_regular_project")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags | getattr(os, "O_BINARY", 0))
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ContextError("not_regular_project")
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ContextError("project_too_large")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ContextError("invalid_project_encoding") from None


def _string(raw: str) -> str | None:
    # Only accept a single quoted literal, optionally followed by a comment.
    if not raw.startswith('"'):
        return None
    try:
        value, end = json.JSONDecoder().raw_decode(raw)
    except ValueError:
        return None
    tail = raw[end:].strip()
    if tail and not tail.startswith(";"):
        return None
    return value if 0 < len(value) <= 512 and value.isprintable() else None


def _resource(value: str | None) -> str | None:
    if not value:
        return None
    if re.fullmatch(r"uid://[a-z0-9]+", value):
        return value
    if value.startswith("res://") and not any(c in value[6:] for c in ":\\"):
        if all(part not in ("", ".", "..") for part in value[6:].split("/")):
            return value
    return None


def _lines(text: str):
    """Ignore continuation lines inside strings such as project descriptions."""
    quoted = False
    for line in text.split("\n"):
        continuation = quoted
        for token in re.finditer(r'\\.|[";]', line):
            if token[0] == ";" and not quoted:
                break
            if token[0] == '"':
                quoted = not quoted
        if not continuation and not quoted:
            yield line.strip()


def _declarations(text: str) -> dict:
    section = ""
    name = scene = version = None
    autoloads = {}
    for line in _lines(text):
        if line.startswith("["):
            section = line.partition(";")[0].strip()
            continue
        key, _, raw = line.partition("=")
        key, raw = key.strip(), raw.strip()
        if section == "[application]":
            if key == "config/name":
                name = _string(raw)
            elif key == "run/main_scene":
                scene = _resource(_string(raw))
            elif key == "config/features":
                match = re.match(r'PackedStringArray\(\s*"(\d{1,3}\.\d{1,3})"\s*[,)]', raw)
                version = match[1] if match else None
        elif section == "[autoload]" and key.isidentifier() and len(key) <= 128:
            path = _resource((_string(raw) or "").removeprefix("*"))
            if path:
                autoloads[key] = path
    return {"project_name": name, "godot_version_hint": version, "main_scene": scene,
            "autoloads": autoloads}


def _present(path: Path, check) -> bool:
    try:
        return check(path.lstat().st_mode)
    except OSError:
        return False


def context(root: Path) -> dict:
    try:
        text = _read_project(root / "project.godot")
    except FileNotFoundError:
        raise ContextError("project_not_found") from None
    except OSError:
        raise ContextError("unreadable_project") from None
    docs = [name for name in DOCUMENTS if _present(root / name, stat.S_ISREG)]
    if _present(root / "docs", stat.S_ISDIR):
        docs.extend(f"docs/{name}" for name in GUIDES
                    if _present(root / "docs" / name, stat.S_ISREG))
    return {
        "engine": "godot",
        **_declarations(text),
        "directories": [name for name in DIRECTORIES if _present(root / name, stat.S_ISDIR)],
        "docs": docs,
    }


def render_context(report: dict) -> str:
    lines = [
        f"Godot project: {report['project_name'] or 'unknown'}",
        f"Version hint: {report['godot_version_hint'] or 'unknown'}",
        f"Main scene: {report['main_scene'] or 'unknown'}",
        "Autoloads:",
    ]
    lines.extend(f"  {name} -> {path}" for name, path in report["autoloads"].items())
    if not report["autoloads"]:
        lines.append("  none detected")
    lines.append("Directories: " + (", ".join(report["directories"]) or "none detected"))
    lines.append("Docs: " + (", ".join(report["docs"]) or "none detected"))
    return "\n".join(lines)
