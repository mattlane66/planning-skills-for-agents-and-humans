"""Shared bounded JSON transport for fixed, authorized provider endpoints."""
from __future__ import annotations

import json
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

USER_AGENT = "LeadUserResearch/1.0 (bounded public research)"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        from urllib.error import HTTPError
        raise HTTPError(req.full_url, code, "Provider redirect refused", headers, fp)


def fetch_json(url, *, params=None, body=None, token=None, headers=None, timeout=30, max_bytes=2_000_000):
    if params:
        url += "?" + urlencode(params)
    request_headers = {"Accept": "application/json", "User-Agent": USER_AGENT, **(headers or {})}
    if token:
        if not token.isascii() or any(ord(char) <= 32 or ord(char) == 127 for char in token):
            raise ValueError("Invalid provider credential")
        request_headers["Authorization"] = f"Bearer {token}"
    content = json.dumps(body, ensure_ascii=False, allow_nan=False).encode() if body is not None else None
    if content is not None:
        request_headers["Content-Type"] = "application/json"
    with build_opener(NoRedirect()).open(Request(url, data=content, headers=request_headers), timeout=timeout) as response:
        data = response.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("Provider response exceeds inspection limit")
    return json.loads(data)
