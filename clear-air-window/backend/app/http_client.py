from __future__ import annotations

import time
from typing import Any

import httpx

from app.config import get_settings
from app.errors import AppError


def request_json(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    params: dict[str, Any] | None = None,
    timeout: float | None = None,
) -> Any:
    settings = get_settings()
    timeout = timeout or settings.http_timeout_seconds
    retries = settings.http_max_retries
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True) as client:
                response = client.request(method, url, headers=headers, params=params)
            if response.status_code in {429, 500, 502, 503, 504} and attempt < retries:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after and retry_after.isdigit() else 0.4 * (2**attempt)
                time.sleep(min(delay, 4.0))
                continue
            if response.status_code == 401:
                raise AppError("SOURCE_UNAUTHORIZED", "The environmental data source rejected the credentials.", 502)
            if response.status_code == 403:
                raise AppError("SOURCE_FORBIDDEN", "The environmental data source refused the request.", 502)
            if response.status_code == 404:
                raise AppError("SOURCE_NOT_FOUND", "The requested environmental record was not found.", 404)
            if response.status_code == 429:
                raise AppError("SOURCE_RATE_LIMITED", "The environmental data source rate-limited the request.", 429)
            if response.status_code >= 500:
                raise AppError("SOURCE_UNAVAILABLE", "The environmental data source is temporarily unavailable.", 502)
            if response.status_code >= 400:
                raise AppError(
                    "SOURCE_REQUEST_FAILED",
                    "The environmental data source rejected the request.",
                    502,
                    {"status_code": response.status_code},
                )
            return response.json()
        except AppError:
            raise
        except httpx.TimeoutException as exc:
            last_error = exc
            if attempt >= retries:
                raise AppError("SOURCE_TIMEOUT", "The environmental data source timed out.", 504) from exc
            time.sleep(0.4 * (2**attempt))
        except httpx.HTTPError as exc:
            last_error = exc
            if attempt >= retries:
                raise AppError(
                    "SOURCE_UNAVAILABLE", "The environmental data source could not be reached.", 502
                ) from exc
            time.sleep(0.4 * (2**attempt))
    raise AppError("SOURCE_UNAVAILABLE", "The environmental data source could not be reached.", 502) from last_error
