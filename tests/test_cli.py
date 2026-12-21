import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CliTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def cli(self, *args, status=0, **env):
        result = subprocess.run(
            [sys.executable, "-I", "-m", "forgehand", *args],
            cwd=self.root, env={**os.environ, **env},
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, status, result.stderr)
        return result

    def test_version_and_help(self):
        self.assertRegex(self.cli("--version").stdout, r"^ForgeHand \d+\.\d+\.\d+")
        self.assertIn("inspect", self.cli("--help").stdout)
        self.cli("release", status=2)

    def test_doctor_checks_path_without_running_tools(self):
        tool = self.root / ("git.exe" if os.name == "nt" else "git")
        tool.write_text("#!/bin/sh\n: > ./executed\n", encoding="utf-8")
        tool.chmod(0o755)
        data = json.loads(self.cli("doctor", "--json", PATH=str(self.root)).stdout)
        self.assertTrue(data["tools"]["git"])
        self.assertFalse(data["tools"]["adb"])
        self.assertNotIn(str(self.root), str(data))
        self.assertFalse((self.root / "executed").exists())

    def test_markers_without_loading_project(self):
        (self.root / "project.godot").touch()
        (self.root / "pyproject.toml").write_text("invalid TOML", encoding="utf-8")
        (self.root / "private.xcodeproj").mkdir()
        (self.root / "pom.xml").mkdir()
        (self.root / "pom.xml" / "package.json").touch()
        (self.root / "sitecustomize.py").write_text("open('executed','w').close()")
        data = json.loads(self.cli("inspect", "--json").stdout)
        self.assertEqual(data, {
            "schema_version": 1, "command": "inspect",
            "markers": {".xcodeproj": "xcode", "project.godot": "godot",
                        "pyproject.toml": "python"},
        })
        self.assertFalse((self.root / "executed").exists())

    def test_empty_directory_and_symlink(self):
        if os.name != "nt":
            (self.root / "file").touch()
            (self.root / "pom.xml").symlink_to("file")
        self.assertIn("No recognized", self.cli("inspect", ".").stdout)

    def test_xcode_project_names_do_not_leak(self):
        (self.root / "ClientA.xcodeproj").mkdir()
        (self.root / "ClientB.xcodeproj").mkdir()
        (self.root / "ClientA.xcworkspace").mkdir()

        decoys = self.root / "decoys"
        decoys.mkdir()
        (decoys / "Decoy.xcworkspace").touch()

        text = self.cli("inspect", str(self.root)).stdout
        self.assertEqual(text.splitlines(), [
            "xcode      .xcworkspace",
            "xcode      .xcodeproj",
        ])
        for private_name in ("ClientA", "ClientB", "Decoy"):
            self.assertNotIn(private_name, text)

        data = json.loads(self.cli("inspect", str(self.root), "--json").stdout)
        self.assertEqual(data, {
            "schema_version": 1,
            "command": "inspect",
            "markers": {
                ".xcworkspace": "xcode",
                ".xcodeproj": "xcode",
            },
        })
        serialized = json.dumps(data)
        for private_name in ("ClientA", "ClientB", "Decoy"):
            self.assertNotIn(private_name, serialized)

        self.assertEqual(
            self.cli("inspect", str(decoys), "--json").stdout.strip(),
            json.dumps({
                "schema_version": 1,
                "command": "inspect",
                "markers": {},
            }),
        )

    def test_unreadable_directory(self):
        for path in ("missing", "file"):
            (self.root / "file").touch()
            result = self.cli("inspect", path, "--json", status=1)
            self.assertEqual(json.loads(result.stdout)["error"], "unreadable_directory")
            self.assertEqual(result.stderr, "")
        self.assertIn("cannot read", self.cli("inspect", "missing", status=1).stderr)
