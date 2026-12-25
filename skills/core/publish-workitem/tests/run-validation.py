"""Exercise destination verification with disposable local Git repositories."""
import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit


HELPER = Path(__file__).resolve().parents[1] / "scripts" / "verify-push.py"


def main():
    with tempfile.TemporaryDirectory() as root:
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

        def verify(branch, sha, reason=None, cwd=root):
            """Expect success without a reason, otherwise a failure that names it."""
            result = subprocess.run([sys.executable, str(HELPER), "origin", branch, sha],
                                    cwd=cwd, text=True, capture_output=True, timeout=30)
            if (result.returncode == 0) != (reason is None) or (reason or "") not in result.stderr:
                sys.exit(f"Unexpected result for {branch}: {result.stdout} {result.stderr}")

        git("init", "--quiet", "-b", "feature")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
            "commit", "--quiet", "--allow-empty", "-m", "fixture")
        sha = git("rev-parse", "HEAD")
        # A distinct fetch URL must never substitute for the actual push destination.
        git("remote", "add", "origin", ".")
        verify("feature", sha)
        git("remote", "set-url", "origin", "./unavailable")
        git("remote", "set-url", "--push", "origin", ".")
        verify("feature", sha)
        verify("missing", sha, "doesn't exist at the destination")
        verify("feature", "0" * len(sha), "isn't the approved commit")
        git("branch", "older")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
            "commit", "--quiet", "--allow-empty", "-m", "next")
        verify("older", git("rev-parse", "HEAD"), "points to a different commit")
        with tempfile.TemporaryDirectory() as outside:
            verify("feature", sha, "Run the script from the work item's worktree", cwd=outside)
        git("remote", "set-url", "--add", "--push", "origin", "./other")
        verify("feature", git("rev-parse", "HEAD"), "exactly one usable push URL")
        spec = importlib.util.spec_from_file_location("verify_push", HELPER)
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        for url, risky in (("https://org@dev.azure.com/org/p/_git/r", False), ("https://dev.azure.com/org/p/_git/r", False),
                           ("ssh://git@ssh.dev.azure.com/v3/org/p/r", False), ("https://secret@dev.azure.com/org/p/_git/r", True),
                           ("https://org:secret@dev.azure.com/org/p/_git/r", True), ("https://org@example.com/org/r", True)):
            if helper.may_hold_credentials(urlsplit(url)) != risky:
                sys.exit(f"Wrong credential check for {url}")
        print("PASS: verified the actual push URL, branch, approved SHA and failure reasons")


if __name__ == "__main__":
    main()
