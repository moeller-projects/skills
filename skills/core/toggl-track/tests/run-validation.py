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


def main():
    check_quota()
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
