"""Run an exact PR head inside an offline container using trusted base files."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile

REPOSITORY = "https://github.com/BehaviorForge/forgehand.git"
TEST_DRIVER = Path(__file__).with_name("test.sh")


def fetch_archive(directory: Path, number: str, expected: str) -> Path:
    """Fetch without credentials or a checkout. Reject stale approvals."""
    if not re.fullmatch(r"[1-9][0-9]{0,8}", number):
        raise ValueError("Invalid pull request number")
    if not re.fullmatch(r"[0-9a-f]{40}", expected) or expected == "0" * 40:
        raise ValueError("Invalid head SHA")

    repo = directory / "repo"
    subprocess.run(["git", "init", "-q", "--bare", repo], check=True)
    git = ["git", "-C", repo]
    subprocess.run(
        [*git, "-c", "credential.helper=", "-c", "http.followRedirects=false",
         "fetch", "--depth=1", "--no-tags", REPOSITORY, f"refs/pull/{number}/head"],
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        check=True,
    )
    actual = subprocess.check_output(
        [*git, "rev-parse", "--verify", "FETCH_HEAD"], text=True
    ).strip()
    if actual != expected:
        raise ValueError(f"Head changed to {actual}. Review again.")

    # Keep the candidate's .gitattributes from excluding or rewriting test files.
    (repo / "info" / "attributes").write_text(
        "* -export-ignore -export-subst\n", encoding="ascii"
    )
    archive = directory / "source.tar"
    with archive.open("wb") as stream:
        subprocess.run([*git, "archive", "--format=tar", actual], stdout=stream, check=True)
    return archive


def test_archive(archive: Path) -> None:
    # Only the tar stream crosses from the candidate into the container.
    # The shell program is built entirely from the trusted base checkout.
    script = """set -eu
cd /tmp
mkdir source
tar -xf - -C source
python -m venv --system-site-packages /tmp/venv
export PATH="/tmp/venv/bin:$PATH"
cd source
""" + TEST_DRIVER.read_text(encoding="utf-8")
    command = [
        "docker", "run", "--rm", "--pull=never", "--network=none",
        "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--pids-limit=128", "--memory=768m", "--cpus=1", "--user=10001:10001",
        "--tmpfs", "/tmp:rw,exec,nosuid,nodev,size=384m",
        "--env", "HOME=/tmp", "--env", "PIP_NO_CACHE_DIR=1",
        "-i", "forgehand-review:local", "sh", "-c", script,
    ]
    with archive.open("rb") as stream:
        subprocess.run(command, stdin=stream, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number")
    parser.add_argument("sha")
    args = parser.parse_args()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            archive = fetch_archive(Path(tmp), args.number, args.sha)
            print(f"Testing PR {args.number} at {args.sha}", flush=True)
            test_archive(archive)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Review failed: {error}\n")


if __name__ == "__main__":
    main()
