# src/glfm/responses.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Read HTTP responses and notice the ones that were interrupted.

http.client does not report it when the connection closes too early and the
body is read in parts of a given size.
"""

import http.client

from glfm.utils.safe_http_common import SafeHTTPError, read_limited_response


def check_length(response: http.client.HTTPResponse, received: int) -> None:
    """Raise SafeHTTPError if the body is not as long as Content-Length."""
    expected = response.headers.get("Content-Length")
    if expected and expected.isdecimal() and int(expected) != received:
        raise SafeHTTPError(
            f"The download was interrupted: got {received} of "
            f"{expected} bytes.",
            kind="transport",
        )


def read_complete_response(
    response: http.client.HTTPResponse, max_bytes: int
) -> bytes:
    """Read the whole body, or raise SafeHTTPError."""
    try:
        data = read_limited_response(response, max_bytes)
    except http.client.HTTPException as exc:
        raise SafeHTTPError(
            f"The download was interrupted: {exc!r}", kind="transport"
        ) from exc
    check_length(response, len(data))
    return data
