import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from xcode_fixture import PROJECT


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

    def test_modules(self):
        (self.project / "project.pbxproj").write_text(PROJECT)
        data = self.report("--modules")
        self.assertNotIn("private", json.dumps(data).lower())
        self.assertEqual(data["warnings"], [])
        app, core, tests = data["modules"][self.project.name]
        self.assertEqual(app, {
            "name": "Demo App", "type": "application", "depends_on": ["Core"],
            "configurations": [{"name": "Debug", "ios": "17.0", "swift": "5.0"}],
        })
        self.assertEqual(core["type"], "framework")
        self.assertEqual(tests["type"], "unit-tests")
        self.assertIn("Demo App (application) -> Core", self.cli("context", "--modules"))
        self.assertNotIn("modules", self.report())

    def test_bad_metadata_keeps_other_projects(self):
        other = self.root / "Other.xcodeproj"
        other.mkdir()
        (other / "project.pbxproj").write_text(PROJECT.replace("17.0", '"$(inherited)"'))
        for malformed in ("{" * 100, "{ objects = {}; }", "private" * 600000):
            (self.project / "project.pbxproj").write_text(malformed)
            report = self.report("--modules")
            self.assertEqual(len(report["warnings"]), 1)
            self.assertIsNone(report["modules"][other.name][0]["configurations"][0]["ios"])
            self.assertNotIn("private", json.dumps(report))
        self.assertEqual(self.report("--modules", "--platform", "godot", status=1)["error"],
                         "unsupported_view")

    def test_schemes_and_plans(self):
        (self.project / "project.pbxproj").write_text(PROJECT)
        folder = self.root / "Game.xcworkspace/xcshareddata/xcschemes"
        folder.mkdir(parents=True)
        (folder / "CI.xcscheme").write_text("""
        <Scheme>
          <BuildAction><BuildActionEntries><BuildActionEntry>
            <BuildableReference BlueprintName="Demo App"/>
          </BuildActionEntry></BuildActionEntries></BuildAction>
          <TestAction>
            <Testables><TestableReference><BuildableReference BlueprintName="DemoTests"/>
            </TestableReference></Testables>
            <TestPlans><TestPlanReference reference="container:private/CI.xctestplan"/></TestPlans>
            <EnvironmentVariable value="private"/>
          </TestAction>
        </Scheme>""")
        (self.root / "CI.xctestplan").write_text(json.dumps({
            "testTargets": [{"target": {"name": "DemoTests"}}], "secret": "private",
        }))
        data = self.report("--tests")
        self.assertNotIn("private", json.dumps(data))
        self.assertNotIn("modules", data)
        self.assertEqual(data["test_targets"][self.project.name], ["DemoTests"])
        self.assertEqual(data["test_plans"], {"CI.xctestplan": ["DemoTests"]})
        self.assertEqual(list(data["schemes"].values()), [
            {"build": ["Demo App"], "tests": ["DemoTests"], "plans": ["CI.xctestplan"]}])
        self.assertIn("CI.xcscheme", self.cli("context", "--tests"))

    def test_malformed_scheme_and_plan(self):
        folder = self.project / "xcshareddata/xcschemes"
        folder.mkdir(parents=True)
        (folder / "Bad.xcscheme").write_text('<!DOCTYPE Scheme><Scheme/>')
        (self.root / "Bad.xctestplan").write_text("null")
        data = self.report("--tests")
        self.assertEqual(data["schemes"], {})
        self.assertEqual(data["test_plans"], {})
        self.assertEqual(len(data["warnings"]), 3)
