"""Exercise destination verification with disposable local Git repositories."""
import importlib.util
import os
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

        def verify(branch, sha, reason=None, cwd=root, before=False):
            """Expect success without a reason, otherwise a failure that names it."""
            result = subprocess.run([sys.executable, str(HELPER), "origin", branch, sha, *(["--before-push"] if before else [])],
                                    cwd=cwd, text=True, capture_output=True, timeout=30)
            if (result.returncode == 0) != (reason is None) or (reason or "") not in result.stderr:
                sys.exit(f"Unexpected result for {branch}: {result.stdout} {result.stderr}")
            return result.stdout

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
        verify("feature", git("rev-parse", "HEAD"), "exactly one usable push URL. Stop before the push", before=True)

        # The documented push must reach one branch only, whatever the Git config says.
        head, bare = git("rev-parse", "HEAD"), os.path.join(root, "bare.git")
        git("init", "--quiet", "--bare", bare)
        git("remote", "remove", "origin")
        git("remote", "add", "origin", bare)
        git("config", "push.followTags", "true")
        git("config", "remote.origin.push", "refs/heads/*:refs/heads/mapped/*")
        git("tag", "feature")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "tag.gpgsign=false", "tag", "-a", "v1", "-m", "v1")
        if "the branch is new" not in verify("feature", head, before=True):
            sys.exit("Missing destination branch wasn't reported before the push")
        verify("feature", "0" * len(head), "isn't the approved commit", before=True)
        git("push", "--quiet", "--no-follow-tags", "--recurse-submodules=check", "origin", f"{head}:refs/heads/feature")
        verify("feature", head)
        if f"holds now: {head}" not in verify("feature", head, before=True):
            sys.exit("Existing destination commit wasn't reported before the push")
        if git("ls-remote", bare).splitlines() != [f"{head}\trefs/heads/feature"]:
            sys.exit(f"The push changed more than the branch: {git('ls-remote', bare)}")
        spec = importlib.util.spec_from_file_location("verify_push", HELPER)
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        for url, risky in (("https://org@dev.azure.com/org/p/_git/r", False), ("https://dev.azure.com/org/p/_git/r", False),
                           ("ssh://git@ssh.dev.azure.com/v3/org/p/r", False), ("https://secret@dev.azure.com/org/p/_git/r", True),
                           ("https://org:secret@dev.azure.com/org/p/_git/r", True), ("https://org@example.com/org/r", True)):
            if helper.may_hold_credentials(urlsplit(url)) != risky:
                sys.exit(f"Wrong credential check for {url}")
        if helper.without_credentials("https://org:secret@dev.azure.com/org/p/_git/r?t=1") != "https://dev.azure.com/org/p/_git/r":
            sys.exit("The shown destination must not contain credentials")
        print("PASS: verified the actual push URL, branch, approved SHA and failure reasons")


if __name__ == "__main__":
    main()
