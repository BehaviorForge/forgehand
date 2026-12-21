import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class XcodeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "Example App"
        self.root.mkdir()
        self.project = self.root / "Demo.xcodeproj"
        self.project.mkdir()

    def cli(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, "-I", "-m", "forgehand", *args], cwd=self.root,
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn(str(self.root), result.stdout + result.stderr)
        return result.stdout

    def report(self, *args, status=0):
        return json.loads(self.cli("context", "--json", *args, status=status))

    def test_discovery(self):
        for name in ("A Game.xcodeproj", "App.xcworkspace", "Sources", "Tests", "docs"):
            (self.root / name).mkdir()
        for name in ("Package.swift", "Package.resolved", "Podfile", "Podfile.lock",
                     "docs/TESTING.md", "README.md", "Fake.xcodeproj"):
            (self.root / name).write_bytes(b"\xff")
        (self.root / "Sources/Nested.xcodeproj").mkdir()
        self.assertEqual(self.report(str(self.root)), {
            "schema_version": 1, "command": "context", "engine": "xcode",
            "projects": ["A Game.xcodeproj", "Demo.xcodeproj"],
            "workspaces": ["App.xcworkspace"],
            "directories": ["Sources", "Tests"], "docs": ["README.md", "docs/TESTING.md"],
            "dependency_files": ["Package.swift", "Package.resolved", "Podfile", "Podfile.lock"],
        })
        self.assertIn("Workspaces: App.xcworkspace", self.cli("context"))
        self.assertNotIn("Demo", self.cli("inspect", "--json"))

    def test_mixed_root(self):
        (self.root / "project.godot").touch()
        self.assertEqual(self.report()["engine"], "godot")
        self.assertEqual(self.report("--platform", "ios")["engine"], "xcode")
        self.assertEqual(self.report("--platform", "godot")["engine"], "godot")
        self.cli("context", "--platform", "other", status=2)

    def test_package_only(self):
        self.project.rmdir()
        (self.root / "Package.swift").touch()
        self.assertEqual(self.report()["projects"], [])
        self.assertEqual(self.report("--platform", "godot", status=1)["error"], "project_not_found")

    @unittest.skipIf(os.name == "nt", "requires POSIX symlinks")
    def test_skip_links_and_control_characters(self):
        (self.root / "Link.xcworkspace").symlink_to(self.project)
        (self.root / "Bad\nName.xcodeproj").mkdir()
        (self.root / "Podfile").symlink_to("missing")
        data = self.report()
        self.assertEqual(data["workspaces"], [])
        self.assertEqual(data["projects"], [self.project.name])
        self.assertEqual(data["dependency_files"], [])
