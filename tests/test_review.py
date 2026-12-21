import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "review", Path(__file__).resolve().parents[1] / "ci" / "review.py"
)
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class ReviewTest(unittest.TestCase):
    def test_invalid_inputs_never_reach_git(self):
        with patch.object(subprocess, "run") as run:
            for number, sha in [("0", "a" * 40), ("1/other", "a" * 40),
                                ("1", "0" * 40), ("1", "a" * 39), ("1", "z" * 40)]:
                with self.subTest(number=number, sha=sha), self.assertRaises(ValueError):
                    review.fetch_archive(Path("."), number, sha)
            run.assert_not_called()

    def test_stale_head_stops_before_archive(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(subprocess, "run") as run,
            patch.object(subprocess, "check_output", return_value="b" * 40),
        ):
            with self.assertRaisesRegex(ValueError, "Head changed"):
                review.fetch_archive(Path(tmp), "42", "a" * 40)
            self.assertEqual(run.call_count, 2)
            fetch = run.call_args.args[0]
            self.assertIn("credential.helper=", fetch)
            self.assertIn("http.followRedirects=false", fetch)
            self.assertEqual(fetch[-1], "refs/pull/42/head")
            self.assertEqual(run.call_args.kwargs["env"]["GIT_TERMINAL_PROMPT"], "0")
            self.assertFalse((Path(tmp) / "source.tar").exists())

    def test_container_isolation_and_failure_propagation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(subprocess, "run") as run:
            archive = Path(tmp) / "source.tar"
            archive.touch()
            run.side_effect = subprocess.CalledProcessError(1, "docker")
            with self.assertRaises(subprocess.CalledProcessError):
                review.test_archive(archive)
            args = run.call_args.args[0]
            self.assertEqual(args[:2], ["docker", "run"])
            for flag in ("--rm", "--pull=never", "--network=none", "--read-only",
                         "--cap-drop=ALL", "--security-opt=no-new-privileges",
                         "--pids-limit=128", "--memory=768m", "--cpus=1",
                         "--user=10001:10001", "/tmp:rw,exec,nosuid,nodev,size=384m"):
                self.assertIn(flag, args)
            self.assertEqual([args[i+1] for i, arg in enumerate(args) if arg == "--env"],
                             ["HOME=/tmp", "PIP_NO_CACHE_DIR=1"])
            self.assertFalse(any(arg.startswith(("--volume", "-v", "--mount")) for arg in args))
            self.assertTrue(args[-1].endswith(review.TEST_DRIVER.read_text()))
            self.assertEqual(run.call_args.kwargs["stdin"].name, str(archive))
            self.assertTrue(run.call_args.kwargs["check"])
