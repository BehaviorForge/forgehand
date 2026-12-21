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

    def test_dependency_sources(self):
        project = PROJECT.replace("targets =", "packageReferences = (K,); targets =").replace(
            "dependencies =", "packageProductDependencies = (R,); dependencies =").replace(
            "objects = {", '''objects = {
                R = {productName = UI;};
                K = {isa = XCLocalSwiftPackageReference; relativePath = "../private/Shared";};''')
        (self.project / "project.pbxproj").write_text(project)
        (self.root / "Podfile.lock").write_text(
            "PODS:\n  - Lib/Core (1.2.0):\n    - Other\n\nSPEC REPOS:\n  private:\n")
        lock = self.project / "project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
        lock.parent.mkdir(parents=True)
        for version in (1, 2, 3):
            pin = {"location": "https://private", "state": {"version": "2.0.0-beta.1"}}
            pin["package" if version == 1 else "identity"] = "Example"
            pins = {"pins": [pin]}
            lock.write_text(json.dumps({"version": version, **({"object": pins} if version == 1 else pins)}))
            data = self.report("--dependencies")
            self.assertEqual(data["warnings"], [])
            self.assertNotIn("private", json.dumps(data))
            self.assertEqual(data["package_products"][self.project.name], {"Demo App": ["UI"]})
            self.assertEqual(data["local_packages"][self.project.name], ["Shared"])
            self.assertEqual(data["locked_dependencies"]["Podfile.lock"],
                             [{"name": "Lib/Core", "version": "1.2.0"}])
            self.assertEqual(data["locked_dependencies"][lock.relative_to(self.root).as_posix()],
                             [{"name": "Example", "version": "2.0.0-beta.1"}])
        self.assertIn("Lib/Core 1.2.0", self.cli("context", "--dependencies"))
        graph = self.report("--architecture")["architecture"]
        self.assertEqual(graph["Demo.xcodeproj/Demo App"]["type"], "application")
        self.assertEqual(graph["Demo.xcodeproj/Demo App"]["links"]["uses"],
                         ["product:Demo.xcodeproj/UI"])
        self.assertEqual(graph["Demo.xcodeproj"]["links"]["references"],
                         ["local:Demo.xcodeproj/Shared"])

    def test_unsupported_lockfiles(self):
        (self.project / "project.pbxproj").write_text(PROJECT)
        (self.root / "Package.resolved").write_text('{"version":99}')
        (self.root / "Podfile.lock").write_text("private")
        report = self.report("--dependencies")
        self.assertEqual(len(report["warnings"]), 2)
        self.assertEqual(report["locked_dependencies"], {})

    def test_architecture_scopes_and_ambiguity(self):
        for project in (self.project, self.root / "Other.xcodeproj"):
            project.mkdir(exist_ok=True)
            (project / "project.pbxproj").write_text(PROJECT)
        folder = self.project / "xcshareddata/xcschemes"
        folder.mkdir(parents=True)
        (folder / "CI.xcscheme").write_text("""
        <Scheme><TestAction>
          <Testables><TestableReference>
            <BuildableReference BlueprintName="DemoTests" ReferencedContainer="container:Demo.xcodeproj"/>
            <BuildableReference BlueprintName="Core"/>
            <BuildableReference BlueprintName="Other" ReferencedContainer="container:../private"/>
          </TestableReference></Testables>
          <TestPlans><TestPlanReference reference="container:Plan.xctestplan"/></TestPlans>
        </TestAction></Scheme>""")
        (self.root / "Plan.xctestplan").write_text(json.dumps({"testTargets": [
            {"target": {"name": "DemoTests", "containerPath": "container:Other.xcodeproj"}}]}))
        data = self.report("--architecture")
        self.assertNotIn("private", json.dumps(data))
        graph = data["architecture"]
        self.assertEqual(graph["Demo.xcodeproj/Demo App"]["links"]["depends_on"],
                         ["Demo.xcodeproj/Core"])
        scheme = graph["Demo.xcodeproj/xcshareddata/xcschemes/CI.xcscheme"]["links"]
        self.assertEqual(scheme["tests"], ["Demo.xcodeproj/DemoTests"])
        self.assertEqual(scheme["unresolved"], ["tests Core", "tests Other"])
        self.assertEqual(scheme["plan"], ["Plan.xctestplan"])
        self.assertEqual(graph["Plan.xctestplan"]["links"]["tests"], ["Other.xcodeproj/DemoTests"])
        self.assertIn("depends_on -> Demo.xcodeproj/Core", self.cli("context", "--architecture"))
        self.cli("context", "--modules", "--architecture", status=2)

    def test_architecture_keeps_partial_results(self):
        (self.root / "Package.resolved").write_text('{"version":3,"pins":[]}')
        data = self.report("--architecture")
        self.assertEqual(data["architecture"], {})
        self.assertEqual(len(data["warnings"]), 1)
        self.assertEqual(data["lockfile_counts"], {"Package.resolved": 0})

    @unittest.skipIf(os.name == "nt", "requires POSIX symlinks")
    def test_map_does_not_follow_links_to_metadata(self):
        outside = self.root.parent / "outside"
        (outside / "xcschemes").mkdir(parents=True)
        (outside / "swiftpm").mkdir()
        (outside / "xcschemes/Secret.xcscheme").write_text("<Scheme/>")
        (outside / "swiftpm/Package.resolved").write_text('{"version":3,"pins":[]}')
        (outside / "project.pbxproj").write_text(PROJECT)
        (self.project / "project.pbxproj").symlink_to(outside / "project.pbxproj")
        (self.project / "xcshareddata").symlink_to(outside)
        (self.project / "project.xcworkspace").mkdir()
        (self.project / "project.xcworkspace/xcshareddata").symlink_to(outside)
        (self.root / "Package.resolved").symlink_to(outside / "swiftpm/Package.resolved")
        data = self.report("--architecture")
        self.assertEqual(data["architecture"], {})
        self.assertEqual(data["lockfile_counts"], {})
        self.assertEqual(len(data["warnings"]), 1)
