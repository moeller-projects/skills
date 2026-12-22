"""Simulate an HTTP redirect without making any network request."""
import io
import sys
import urllib.error
import urllib.request
import urllib.response
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import toggl_api


def main():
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
