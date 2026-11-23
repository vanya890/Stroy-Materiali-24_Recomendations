from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


class ApiError(RuntimeError):
    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


def request_json(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    json_body: Any = None,
    form_body: dict[str, str] | None = None,
    timeout: int = 30,
    retries: int = 2,
) -> Any:
    request_headers = {"Accept": "application/json", **(headers or {})}
    body: bytes | None = None
    if json_body is not None:
        body = json.dumps(json_body).encode("utf-8")
        request_headers.setdefault("Content-Type", "application/json")
    elif form_body is not None:
        body = urllib.parse.urlencode(form_body).encode("utf-8")
        request_headers.setdefault("Content-Type", "application/x-www-form-urlencoded")

    for attempt in range(retries + 1):
        request = urllib.request.Request(url, data=body, headers=request_headers, method=method.upper())
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read()
                if not raw:
                    return {}
                return json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            # Keep response bodies out of logs except for a short, structured API error description.
            if exc.code in {429, 500, 502, 503, 504} and attempt < retries:
                retry_after = exc.headers.get("Retry-After", "")
                delay = int(retry_after) if retry_after.isdigit() else 2 ** attempt
                time.sleep(min(delay, 15))
                continue
            # API descriptions help diagnose permission errors; never log raw bodies or request credentials.
            detail = ""
            try:
                payload = json.loads(exc.read(4096).decode("utf-8", errors="replace"))
                if isinstance(payload, dict):
                    detail = payload.get("description") or payload.get("error_description") or payload.get("message") or ""
            except (json.JSONDecodeError, OSError):
                pass
            detail = " ".join(str(detail).split())[:240]
            suffix = f": {detail}" if detail else ""
            raise ApiError(
                f"HTTP {exc.code} from {urllib.parse.urlsplit(url).netloc}{suffix}", exc.code
            ) from None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            if attempt < retries:
                time.sleep(2 ** attempt)
                continue
            raise ApiError(f"Request failed for {urllib.parse.urlsplit(url).netloc}: {type(exc).__name__}") from None
    raise ApiError("Request failed after retries")


def get_path(value: Any, dotted_path: str | None) -> Any:
    if not dotted_path:
        return value
    current = value
    for part in dotted_path.split("."):
        if isinstance(current, dict):
            current = current.get(part)
        elif isinstance(current, list) and part.isdigit() and int(part) < len(current):
            current = current[int(part)]
        else:
            return None
    return current
