"""Lightweight HTTP endpoint health checker."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import sys
import time
from urllib import error, parse, request


@dataclass(frozen=True)
class HealthResult:
    """Represents the outcome of checking a single endpoint."""

    url: str
    status_code: int | None
    healthy: bool
    latency_ms: float | None = None
    error: str | None = None


def is_valid_url(url: str) -> bool:
    """Return True if the URL uses http/https and includes a network location."""
    parsed = parse.urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def check_endpoint(
    url: str,
    timeout: float = 5.0,
    retries: int = 0,
    retry_delay: float = 0.5,
) -> HealthResult:
    """Perform an HTTP GET request against a single URL with optional retries."""
    if not is_valid_url(url):
        return HealthResult(
            url=url,
            status_code=None,
            healthy=False,
            error="Invalid URL format",
        )

    req = request.Request(
        url,
        method="GET",
        headers={"User-Agent": "ServerHealthMonitor/1.1"},
    )

    for attempt in range(retries + 1):
        start = time.perf_counter()
        try:
            with request.urlopen(req, timeout=timeout) as response:
                elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
                status = response.status
                return HealthResult(
                    url=url,
                    status_code=status,
                    healthy=200 <= status < 400,
                    latency_ms=elapsed_ms,
                )
        except error.HTTPError as exc:
            elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
            last_result = HealthResult(
                url=url,
                status_code=exc.code,
                healthy=False,
                latency_ms=elapsed_ms,
                error=str(exc.reason),
            )
        except error.URLError as exc:
            elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
            last_result = HealthResult(
                url=url,
                status_code=None,
                healthy=False,
                latency_ms=elapsed_ms,
                error=str(exc.reason),
            )
        except TimeoutError:
            elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
            last_result = HealthResult(
                url=url,
                status_code=None,
                healthy=False,
                latency_ms=elapsed_ms,
                error="Request timed out",
            )

        if attempt < retries:
            time.sleep(retry_delay)

    return last_result


def check_all(
    urls: list[str],
    timeout: float = 5.0,
    retries: int = 0,
    retry_delay: float = 0.5,
) -> list[HealthResult]:
    """Check all provided URLs sequentially and return their HealthResult objects."""
    return [
        check_endpoint(
            url,
            timeout=timeout,
            retries=retries,
            retry_delay=retry_delay,
        )
        for url in urls
    ]


def format_report(results: list[HealthResult]) -> str:
    """Format health check results into a readable multi-line report."""
    lines: list[str] = []
    healthy_count = 0

    for result in results:
        latency = (
            f", {result.latency_ms:.1f} ms"
            if result.latency_ms is not None
            else ""
        )
        if result.healthy:
            healthy_count += 1
            lines.append(
                f"[UP]   {result.url} (HTTP {result.status_code}{latency})"
            )
        elif result.status_code is not None:
            lines.append(
                f"[DOWN] {result.url} (HTTP {result.status_code} - {result.error}{latency})"
            )
        else:
            lines.append(f"[DOWN] {result.url} ({result.error}{latency})")

    lines.append(f"Summary: {healthy_count}/{len(results)} endpoints healthy")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Check the HTTP health status of one or more endpoints."
    )
    parser.add_argument(
        "urls",
        nargs="+",
        help="One or more HTTP/HTTPS URLs to check.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="Request timeout in seconds (default: 5.0).",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=0,
        help="Number of retry attempts after a failed request (default: 0).",
    )
    parser.add_argument(
        "--retry-delay",
        type=float,
        default=0.5,
        help="Delay in seconds between retry attempts (default: 0.5).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point returning 0 if all endpoints are healthy, else 1."""
    args = parse_args(argv)
    results = check_all(
        args.urls,
        timeout=args.timeout,
        retries=args.retries,
        retry_delay=args.retry_delay,
    )
    print(format_report(results))
    return 0 if all(item.healthy for item in results) else 1


if __name__ == "__main__":
    sys.exit(main())