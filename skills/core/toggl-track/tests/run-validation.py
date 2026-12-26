"""Exercise the transport with simulated responses and no network access."""
import io
import json
import os
import sys
import urllib.error
import urllib.request
import urllib.response
from pathlib import Path
from email.message import Message
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import toggl_api


def check_quota():
    headers = Message()
    headers["x-toggl-quota-remaining"] = "0"
    headers["X-Toggl-Quota-Resets-In"] = "123"
    headers["Set-Cookie"] = "private"
    for opt_in, code in ((False, 200), (True, 200), (True, 402), (True, 429)):
        args = ["toggl_api.py", "core", "GET", "/me"] + (["--quota"] if opt_in else [])
        stdout, stderr = io.TextIOWrapper(io.BytesIO()), io.StringIO()
        with patch.dict(os.environ, TOGGL_API_TOKEN="dummy"), patch.object(sys, "argv", args), \
                patch.object(sys, "stdout", stdout), patch.object(sys, "stderr", stderr), \
                patch.object(toggl_api.OPENER, "open") as transport:
            if code == 200:
                transport.return_value = urllib.response.addinfourl(io.BytesIO(b"[]"), headers, "unused", code)
            else:
                transport.side_effect = urllib.error.HTTPError("unused", code, "", headers, io.BytesIO(b"error"))
            assert toggl_api.main() == (0 if code == 200 else 1)
            transport.assert_called_once()
        assert stdout.buffer.getvalue() == (b"[]\n" if code == 200 else b"")
        if opt_in:
            assert json.loads(stderr.getvalue().splitlines()[0]) == {"remaining": 0, "resets_in": 123}
            assert "private" not in stderr.getvalue()
            if code != 200:
                assert f"HTTP {code}" in stderr.getvalue()
        else:
            assert not stderr.getvalue()
    headers.replace_header("x-toggl-quota-remaining", "invalid")
    del headers["X-Toggl-Quota-Resets-In"]
    with patch.object(sys, "stderr", io.StringIO()) as stderr:
        toggl_api.report_quota(headers)
        assert json.loads(stderr.getvalue()) == {"remaining": None, "resets_in": None}
    print("PASS: optional quota metadata is bounded and keeps response bodies intact")


def check_redaction():
    body = b'{"api_token":"secret-1", "email":"a@example.com", "workspaces":[{"api_token" : "secret-2","id":7}]}'
    for code in (200, 403):
        stdout, stderr = io.TextIOWrapper(io.BytesIO()), io.StringIO()
        with patch.dict(os.environ, TOGGL_API_TOKEN="secret-1"), \
                patch.object(sys, "argv", ["toggl_api.py", "core", "GET", "me"]), \
                patch.object(sys, "stdout", stdout), patch.object(sys, "stderr", stderr), \
                patch.object(toggl_api.OPENER, "open") as transport:
            if code == 200:
                transport.return_value = urllib.response.addinfourl(io.BytesIO(body), Message(), "unused", code)
            else:
                transport.side_effect = urllib.error.HTTPError("unused", code, "", Message(), io.BytesIO(body))
            assert toggl_api.main() == (0 if code == 200 else 1)
        shown = stdout.buffer.getvalue().decode() + stderr.getvalue()
        assert "secret-" not in shown and shown.count("[REDACTED]") == 2, shown
        if code == 200:
            assert json.loads(shown)["workspaces"] == [{"api_token": "[REDACTED]", "id": 7}]
    print("PASS: account tokens stay out of response bodies and errors")


def check_path():
    for path in ("me/time_entries?start_date=2026-01-01", "me?", "me/../x", "me#x"):
        stderr = io.StringIO()
        with patch.dict(os.environ, TOGGL_API_TOKEN="dummy"), patch.object(sys, "stderr", stderr), \
                patch.object(sys, "argv", ["toggl_api.py", "core", "GET", path, "--query", "end_date=2026-01-02"]), \
                patch.object(toggl_api.OPENER, "open") as transport:
            assert toggl_api.main() == 2, path
            transport.assert_not_called()
        assert ("--query" in stderr.getvalue()) == ("?" in path), path
    print("PASS: query strings, traversal and fragments in the path are refused before a request")


def main():
    check_quota()
    check_redaction()
    check_path()
    request = urllib.request.Request("https://api.track.toggl.com/api/v9/me", headers={"Authorization": "Basic dummy"})
    for code in (301, 302, 303, 307, 308):
        response = urllib.response.addinfourl(io.BytesIO(), {"location": "https://example.invalid/other"},
                                             request.full_url, code)
        response.msg = "Redirect"
        with patch.object(toggl_api.OPENER, "_open", return_value=response) as transport:
            try:
                toggl_api.OPENER.open(request, timeout=1)
            except urllib.error.HTTPError as error:
                if error.code != code:
                    raise
                error.close()
            else:
                sys.exit(f"Redirect {code} was accepted")
            transport.assert_called_once_with(request, None)
    print("PASS: redirects cannot forward Toggl credentials")


if __name__ == "__main__":
    main()
