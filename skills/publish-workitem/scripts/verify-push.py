"""Read the Git push destination and fail unless it and HEAD match the approved SHA."""
import argparse
import re
import subprocess
import sys
from urllib.parse import urlsplit


def git(*args):
    return subprocess.check_output(["git", *args], text=True, stderr=subprocess.PIPE, timeout=60).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("remote", help="configured remote name")
    parser.add_argument("branch", help="destination branch without refs/heads/")
    parser.add_argument("sha", help="full approved commit ID")
    args = parser.parse_args()
    ref = "refs/heads/" + args.branch
    if not re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", args.sha):
        parser.error("Expected a full lowercase commit ID")
    try:
        git("check-ref-format", ref)
        if args.remote not in git("remote").splitlines() or git("rev-parse", "HEAD") != args.sha:
            raise ValueError
        urls = git("remote", "get-url", "--push", "--all", "--", args.remote).splitlines()
        if len(urls) != 1 or urls[0].startswith("-"):
            raise ValueError
        # Use the configured name when fetch and push agree, including Azure's
        # https://org@dev.azure.com/... form. Keep credentials out of argv.
        if urls == git("remote", "get-url", "--all", "--", args.remote).splitlines():
            destination = args.remote
        else:
            destination = urls[0]
            if "://" in destination:
                parsed = urlsplit(destination)
                if (parsed.password is not None or parsed.query or parsed.fragment
                        or (parsed.scheme in ("https", "http") and parsed.username)):
                    raise ValueError
        result = git("ls-remote", "--refs", "--exit-code", "--", destination, ref)
        if result != f"{args.sha}\t{ref}":
            raise ValueError
    except (OSError, ValueError, subprocess.SubprocessError):
        sys.exit("Cannot confirm one destination ref at the approved HEAD. Stop before PR writes.")
    print(result)


if __name__ == "__main__":
    main()
