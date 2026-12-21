import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class ContextTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "Sample game"
        self.root.mkdir()
        self.project = self.root / "project.godot"

    def run_cli(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, "-I", "-m", "forgehand", *args],
            cwd=self.root, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn(str(self.root), result.stdout + result.stderr)
        return result

    def error(self, code):
        result = self.run_cli("context", "--json", status=1)
        self.assertEqual(result.stderr, "")
        self.assertEqual(json.loads(result.stdout), {
            "schema_version": 1, "command": "context", "error": code,
        })

    def test_summary_from_installed_cli(self):
        self.project.write_text(
            '\ufeff; config\n[application]\nconfig/name = "Demo; Game" ; note\n'
            'config/features=PackedStringArray("4.4", "Mobile")\n'
            'run/main_scene="res://scenes/Main Menu.tscn"\n'
            '[autoload]\nMusic="*res://sounds.gd"\nState="res://state.tscn"\n'
            '[other]\nkey="private"\n', encoding="utf-8")
        (self.root / "docs").mkdir()
        (self.root / "docs/TESTING.md").touch()
        (self.root / "scripts").mkdir()
        (self.root / "README.md").write_text("private")
        (self.root / "README.secret").touch()
        (self.root / "scripts/project.godot").write_text("private")
        data = json.loads(self.run_cli("context", str(self.root), "--json").stdout)
        self.assertEqual(data, {
            "command": "context", "schema_version": 1, "engine": "godot",
            "project_name": "Demo; Game", "godot_version_hint": "4.4",
            "main_scene": "res://scenes/Main Menu.tscn",
            "autoloads": {"Music": "res://sounds.gd", "State": "res://state.tscn"},
            "docs": ["README.md", "docs/TESTING.md"], "directories": ["scripts"],
        })
        text = self.run_cli("context").stdout
        self.assertIn("Main scene: res://scenes/Main Menu.tscn", text)
        self.assertIn("Music -> res://sounds.gd", text)
        self.assertNotIn("private", text)

    def test_uid_is_not_resolved_and_unknowns_are_explicit(self):
        self.project.write_text('[application]\nrun/main_scene="uid://abc123"')
        data = json.loads(self.run_cli("context", "--json").stdout)
        self.assertEqual(data["main_scene"], "uid://abc123")
        self.assertIsNone(data["project_name"])
        self.assertIsNone(data["godot_version_hint"])
        self.assertEqual(data["autoloads"], {})

    def test_description_cannot_inject_a_section(self):
        self.project.write_text(
            '[application]\nconfig/description="Demo\n[autoload]\n'
            'Fake=\"res://fake.gd\"\n"\nconfig/name="Real" ; "comment\n'
            'run/main_scene="res://main.tscn"')
        data = json.loads(self.run_cli("context", "--json").stdout)
        self.assertEqual(data["project_name"], "Real")
        self.assertEqual(data["main_scene"], "res://main.tscn")
        self.assertEqual(data["autoloads"], {})

    def test_untrusted_values(self):
        self.project.write_text(
            '[application]\nconfig/name="bad\\u001b[31m"\n'
            'run/main_scene="res://../secret"\n[autoload]\n'
            'Bad="*/private/file"\nOther="res://C:/file"\n'
            'Code=Object(Resource)\n')
        data = json.loads(self.run_cli("context", "--json").stdout)
        self.assertIsNone(data["main_scene"])
        self.assertIsNone(data["project_name"])
        self.assertEqual(data["autoloads"], {})

    def test_input_errors_and_inspect_compatibility(self):
        self.error("project_not_found")
        self.assertIn("project.godot", self.run_cli("context", status=1).stderr)
        self.project.write_bytes(b"\xff")
        self.error("invalid_project_encoding")
        self.assertIn("godot", self.run_cli("inspect").stdout)
        self.project.write_bytes(b"x" * (1024 * 1024 + 1))
        self.error("project_too_large")
        self.project.unlink()
        self.project.mkdir()
        self.error("not_regular_project")

    @unittest.skipIf(os.name == "nt", "requires POSIX symlinks and FIFO")
    def test_no_symlinks_or_special_files(self):
        self.project.symlink_to("elsewhere")
        self.error("not_regular_project")
        self.project.unlink()
        os.mkfifo(self.project)
        self.error("not_regular_project")
        self.project.unlink()
        self.project.touch()
        (self.root / "README.md").touch()
        (self.root / "TESTING.md").touch()
        (self.root / "docs").symlink_to(".")
        (self.root / "scripts").symlink_to(".")
        data = json.loads(self.run_cli("context", "--json").stdout)
        self.assertEqual(data["docs"], ["README.md"])
        self.assertEqual(data["directories"], [])
