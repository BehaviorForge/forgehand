"""Opt-in smoke test for a locally built ForgeHand runtime image."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def run(image, root, *args, status=0):
    name = f"forgehand-smoke-{uuid.uuid4().hex}"
    result = subprocess.run(
        ["docker", "run", "--rm", "--name", name, "--pull=never",
         "--network=none", "--read-only", "--cap-drop=ALL",
         "--security-opt=no-new-privileges",
         "--mount", f"type=bind,src={root},dst=/work,readonly", image, *args],
        capture_output=True, text=True, timeout=60,
    )
    remaining = subprocess.check_output(
        ["docker", "ps", "-aq", "--filter", f"name={name}"], text=True
    )
    check(not remaining.strip(), f"Container still present: {name}")
    check(result.returncode == status, f"{args}: {result.returncode} {result.stderr}")
    return result.stdout


def main():
    image = sys.argv[1] if len(sys.argv) > 1 else "forgehand:local"
    with tempfile.TemporaryDirectory(prefix="forgehand smoke ") as tmp:
        root = Path(tmp).resolve()
        root.chmod(0o755)
        (root / "project.godot").touch()
        (root / "sitecustomize.py").write_text("raise SystemExit(90)", encoding="ascii")
        check("usage:" in run(image, root), "Missing default help")
        check(run(image, root, "--version").startswith("ForgeHand "), "Missing version")
        report = json.loads(run(image, root, "inspect", "--json"))
        check(report["markers"] == {"project.godot": "godot"}, report)
        (root / "Demo.xcodeproj").mkdir()
        context = json.loads(run(image, root, "context", "--platform", "ios", "--json"))
        check(context["projects"] == ["Demo.xcodeproj"], context)
        error = json.loads(run(image, root, "inspect", "missing", "--json", status=1))
        check(error["error"] == "unreadable_directory", error)
        run(image, root, "unknown", status=2)
        check(json.loads(run(image, root, "doctor", "--json"))["os"] == "Linux",
              "Expected the container OS")
    print("Docker smoke tests passed. All seven containers were removed.")


if __name__ == "__main__":
    main()
