"""Read the Git push destination and fail unless it and HEAD match the approved SHA.

With --before-push, check HEAD and the destination without expecting the commit
there yet. Prints where the push would go and what the branch holds now.
"""
import argparse
import re
import subprocess
import sys
from urllib.parse import urlsplit


def git(*args):
    return subprocess.check_output(["git", *args], text=True, stderr=subprocess.PIPE, timeout=60).strip()


def stop(reason):
    sys.exit(f"Push not confirmed: {reason}. Stop before {'the push' if '--before-push' in sys.argv else 'PR writes'}.")


def without_credentials(url):
    """Return a destination that is safe to show."""
    if "://" not in url:
        return url
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc.rpartition('@')[2]}{parts.path}"


def may_hold_credentials(url):
    if url.password is not None or url.query or url.fragment:
        return True
    # Azure's own clone URLs repeat the organization as the user name.
    organization = url.path.split("/")[1:2] if url.hostname == "dev.azure.com" else []
    return url.scheme in ("https", "http") and bool(url.username) and [url.username] != organization


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("remote", help="configured remote name")
    parser.add_argument("branch", help="destination branch without refs/heads/")
    parser.add_argument("sha", help="full approved commit ID")
    parser.add_argument("--before-push", action="store_true", help="check the destination before asking for approval and before pushing")
    args = parser.parse_args()
    ref = "refs/heads/" + args.branch
    if not re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", args.sha):
        parser.error("Expected a full lowercase commit ID")
    try:
        git("rev-parse", "--git-dir")
    except (OSError, subprocess.SubprocessError):
        stop("this directory is not a Git checkout. Run the script from the work item's worktree")
    try:
        git("check-ref-format", ref)
        if args.remote not in git("remote").splitlines():
            stop("the remote isn't configured in this checkout")
        if git("rev-parse", "HEAD") != args.sha:
            stop("HEAD of this checkout isn't the approved commit")
        urls = git("remote", "get-url", "--push", "--all", "--", args.remote).splitlines()
        if len(urls) != 1 or urls[0].startswith("-"):
            stop("the remote doesn't have exactly one usable push URL")
        # Use the configured name when fetch and push agree, including Azure's
        # https://org@dev.azure.com/... form. Keep credentials out of argv.
        if urls == git("remote", "get-url", "--all", "--", args.remote).splitlines():
            destination = args.remote
        else:
            destination = urls[0]
            if "://" in destination and may_hold_credentials(urlsplit(destination)):
                stop("the push URL may contain credentials. Use a push URL without a user name or token")
        result = git("ls-remote", "--refs", "--", destination, ref)
    except (OSError, ValueError, subprocess.SubprocessError):
        stop("Git could not read the branch or destination")
    if args.before_push:
        print(f"destination: {without_credentials(urls[0])} {ref}")
        print(f"holds now: {result.split()[0] if result else 'nothing, the branch is new'}")
        return
    if not result:
        stop("the branch doesn't exist at the destination")
    if result != f"{args.sha}\t{ref}":
        stop("the destination branch points to a different commit")
    print(result)


if __name__ == "__main__":
    main()
