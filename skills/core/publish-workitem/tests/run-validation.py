"""Exercise destination verification with disposable local Git repositories."""
import subprocess
import sys
import tempfile
from pathlib import Path


HELPER = Path(__file__).resolve().parents[1] / "scripts" / "verify-push.py"


def main():
    with tempfile.TemporaryDirectory() as root:
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

        def verify(branch, sha, success):
            result = subprocess.run([sys.executable, str(HELPER), "origin", branch, sha],
                                    cwd=root, text=True, capture_output=True, timeout=30)
            if (result.returncode == 0) != success:
                sys.exit(f"Unexpected result for {branch}: {result.stdout} {result.stderr}")

        git("init", "--quiet", "-b", "feature")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
            "commit", "--quiet", "--allow-empty", "-m", "fixture")
        sha = git("rev-parse", "HEAD")
        # A distinct fetch URL must never substitute for the actual push destination.
        git("remote", "add", "origin", ".")
        verify("feature", sha, True)
        git("remote", "set-url", "origin", "./unavailable")
        git("remote", "set-url", "--push", "origin", ".")
        verify("feature", sha, True)
        verify("missing", sha, False)
        verify("feature", "0" * len(sha), False)
        git("remote", "set-url", "--add", "--push", "origin", "./other")
        verify("feature", sha, False)
        print("PASS: verified the actual push URL, branch and approved SHA")


if __name__ == "__main__":
    main()
