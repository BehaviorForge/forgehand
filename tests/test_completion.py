import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CompletionTests(unittest.TestCase):
    def generate(self, shell, status=0):
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run(
                [sys.executable, "-I", "-m", "forgehand", "completion", shell],
                cwd=root, text=True, capture_output=True, timeout=10,
            )
            self.assertEqual(list(Path(root).iterdir()), [])
        self.assertEqual(result.returncode, status, result.stderr)
        return result.stdout

    def test_script_output_and_unknown_shell(self):
        self.assertIn("compdef _forgehand forgehand", self.generate("zsh"))
        self.assertIn("-F _forgehand forgehand", self.generate("bash"))
        self.assertEqual(self.generate("fish", 2), "")

    @unittest.skipUnless(shutil.which("bash"), "requires Bash")
    def test_bash_candidates(self):
        script = self.generate("bash") + r"""
forgehand() { exit 9; }
check() {
    local expected="$1"
    shift
    COMP_WORDS=(forgehand "$@")
    COMP_CWORD=$#
    _forgehand
    [[ ${#COMPREPLY[@]} == 1 && ${COMPREPLY[0]} == "$expected" ]] || exit 1
}
check inspect ins
check context cont
check ios context --platform i
check 'My App/' context --platform ios My
check --json context --j
check --architecture context --arch
check --dependencies context --dep
check --modules context --mod
check --tests context --tes
check 'My App/' context My
check --json doctor --j
check zsh completion z
check 'My App/' inspect --json My
"""
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / "My App").mkdir()
            (Path(root) / "My File").touch()
            subprocess.run(["bash", "--noprofile", "--norc", "-c", script],
                           cwd=root, check=True, timeout=10)

    @unittest.skipUnless(shutil.which("zsh"), "requires zsh")
    def test_zsh_registration(self):
        script = "autoload -Uz compinit && compinit -D -i || exit 1\n" + self.generate("zsh")
        script += '\n[[ ${_comps[forgehand]} == _forgehand ]]'
        subprocess.run(["zsh", "-f", "-c", script], check=True, timeout=10)
