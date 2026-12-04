"""Regression tests for the without-spec-kit demo script: its expected output, and its exit status."""
import difflib
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT / "examples" / "without-spec-kit"
RUN_SH = DEMO_DIR / "run.sh"
EXPECTED_TXT = DEMO_DIR / "expected.txt"


def normalize_output(text: str) -> str:
    """Replace ephemeral commit hashes and temp paths with fixed placeholders."""
    text = text.replace("\r\n", "\n")
    text = re.sub(r"vs [0-9a-f]{40,64}", "vs <SHA40>", text)
    text = re.sub(r"origin/main \([0-9a-f]{7,12}\)", "origin/main (<SHA8>)", text)
    text = re.sub(r"content at [0-9a-f]{7,12};", "content at <SHA8>;", text)
    text = re.sub(r"/tmp/[^\s]+", "<TMP_PATH>", text)
    return text


def demo_env(shim_dir: Path | None = None) -> dict:
    env = os.environ.copy()
    env.pop("TELOSMITH_BLOCK", None)
    env.pop("TELOSMITH_BASE", None)
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["PYTHONPATH"] = str(ROOT / "src")
    path = [str(Path(sys.executable).parent), env.get("PATH", "")]
    if shim_dir is not None:
        path.insert(0, str(shim_dir))
    env["PATH"] = os.pathsep.join(path)
    return env


def run_demo(env: dict) -> subprocess.CompletedProcess:
    """Run the demo with stderr merged into stdout, in the order a terminal shows them."""
    return subprocess.run(["bash", str(RUN_SH)], cwd=ROOT, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, check=False)


def python3_shim(directory: Path, match: str, status: int) -> Path:
    """Write a `python3` into `directory` that exits `status`, silently, when its arguments contain `match`,
    and otherwise runs this interpreter. Put first on PATH, it makes one demo step fail, or stop failing,
    on purpose. Returns `directory`."""
    shim = directory / "python3"
    shim.write_text("#!/bin/sh\n"
                    f"case \" $* \" in *{shlex.quote(match)}*) exit {status};; esac\n"
                    f"exec {shlex.quote(sys.executable)} \"$@\"\n", encoding="utf-8")
    shim.chmod(0o755)
    return directory


@unittest.skipIf(os.name == "nt", "the demo is a bash script that needs POSIX tools (mktemp, sed -i, git hooks "
                                  "run by bash); not supported on Windows")
class ExampleWithoutSpecKitTest(unittest.TestCase):
    _clean = None

    def setUp(self):
        if shutil.which("git") is None:
            self.skipTest("git is not available on PATH")
        if shutil.which("bash") is None:
            self.skipTest("bash is not available on PATH")

    @classmethod
    def clean_run(cls) -> subprocess.CompletedProcess:
        """One unmodified run of the demo, shared by the tests that read it."""
        if cls._clean is None:
            cls._clean = run_demo(demo_env())
        return cls._clean

    def run_with_shim(self, match: str, status: int) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory(prefix="aec-demo-shim-") as tmp:
            return run_demo(demo_env(python3_shim(Path(tmp), match, status)))

    def test_demo_matches_expected_output(self):
        proc = self.clean_run()
        self.assertEqual(proc.returncode, 0, f"run.sh exited with {proc.returncode}:\n{proc.stdout}")

        actual = normalize_output(proc.stdout)
        expected = EXPECTED_TXT.read_text(encoding="utf-8").replace("\r\n", "\n")
        if actual != expected:
            diff = "".join(
                difflib.unified_diff(
                    expected.splitlines(keepends=True),
                    actual.splitlines(keepends=True),
                    fromfile="expected.txt",
                    tofile="actual",
                )
            )
            self.fail(f"Demo output differs from {EXPECTED_TXT}:\n{diff}")

    def test_expected_hook_veto_is_reported_and_the_demo_goes_on(self):
        """The blocking pre-commit refuses the commit (exit 1); the demo shows that and runs every later step."""
        proc = self.clean_run()
        self.assertEqual(proc.returncode, 0, proc.stdout)
        out = proc.stdout
        veto = out.index("== pre-commit, blocking mode")
        self.assertIn("telosmith pre-commit: blocked (TELOSMITH_BLOCK=1)", out[veto:])
        self.assertLess(veto, out.index("commit exit 1"))
        for later in ("== pre-commit, report-only", "== pre-push", "== append-only guard"):
            self.assertLess(out.index("commit exit 1"), out.index(later), later)
        self.assertEqual(out.splitlines()[-1], "exit 1 (edited in place)")
        self.assertNotIn("run.sh:", out)

    def test_unexpected_setup_error_fails_the_demo(self):
        """`aec init` failing is not a step the demo expects: it stops with a non-zero status."""
        proc = self.run_with_shim("-m aec init ", 3)
        self.assertNotEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("run.sh: unexpected exit 3", proc.stdout)
        self.assertNotIn("== check", proc.stdout)

    def test_unexpected_error_in_a_later_stage_fails_the_demo(self):
        """An unexpected failure after setup (here `aec edges` in the CI impact stage) also stops the demo."""
        proc = self.run_with_shim("-m aec edges . -o", 3)
        self.assertNotEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("== CI impact step", proc.stdout)
        self.assertIn("run.sh: unexpected exit 3", proc.stdout)
        self.assertNotIn("step exit", proc.stdout)
        self.assertNotIn("== append-only guard", proc.stdout)

    def test_unexpected_error_inside_the_report_only_ci_snippet_fails_the_demo(self):
        """The generated CI snippet exits 0 when its snapshot or code-impact fails (report-only by design). The
        demo checks the job summary instead, so either failure still stops it (Codex on #122)."""
        for match in ("-o .aec/before.jsonl", ".aec/before.jsonl .aec/edges.jsonl"):
            with self.subTest(failing=match):
                proc = self.run_with_shim(match, 3)
                self.assertNotEqual(proc.returncode, 0, proc.stdout)
                self.assertIn("run.sh: CI impact step: the job summary has no completed impact report", proc.stdout)
                self.assertNotIn("== append-only guard", proc.stdout)

    def test_checkout_run_needs_no_network(self):
        """From a Telosmith checkout the demo runs with git barred from every remote transport, as the docs say.
        `aec init`'s only network use is git (ls-remote, fetch) to resolve the pin; a checkout pins its own HEAD
        locally. A pip-installed aec has no such HEAD and would need GitHub, which the docs also say."""
        tracked = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--error-unmatch", "src/aec/__init__.py"],
                                 capture_output=True, text=True, check=False)
        if tracked.returncode:
            self.skipTest("not a Telosmith git checkout, so init would resolve its pin over the network")
        env = demo_env()
        env["GIT_ALLOW_PROTOCOL"] = "file"   # git refuses https, ssh and git:// for every command in the run
        proc = run_demo(env)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual(normalize_output(proc.stdout),
                         EXPECTED_TXT.read_text(encoding="utf-8").replace("\r\n", "\n"))

    def test_missing_expected_report_fails_the_demo(self):
        """A step meant to exit non-zero that exits 0 instead (here `code-impact --exit-code` reports nothing)
        is a failure too, not a pass."""
        proc = self.run_with_shim("--exit-code", 0)
        self.assertNotEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("run.sh: expected exit 2, got 0", proc.stdout)
        self.assertNotIn("== append-only guard", proc.stdout)


if __name__ == "__main__":
    unittest.main()
