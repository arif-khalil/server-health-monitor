"""Lightweight HTTP endpoint health checker."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import sys
from urllib import error, parse, request


@dataclass(frozen=True)
class HealthResult:
    """Represents the outcome of checking a single endpoint."""

    url: str
    status_code: int | None
    healthy: bool
    error: str | None = None


def is_valid_url(url: str) -> bool:
    """Return True if the URL uses http/https and includes a network location."""
    parsed = parse.urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def check_endpoint(url: str, timeout: float = 5.0) -> HealthResult:
    """Perform an HTTP GET request against a single URL and return its health status."""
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
        headers={"User-Agent": "ServerHealthMonitor/1.0"},
    )

    try:
        with request.urlopen(req, timeout=timeout) as response:
            status = response.status
            return HealthResult(
                url=url,
                status_code=status,
                healthy=200 <= status < 400,
            )
    except error.HTTPError as exc:
        return HealthResult(
            url=url,
            status_code=exc.code,
            healthy=False,
            error=str(exc.reason),
        )
    except error.URLError as exc:
        return HealthResult(
            url=url,
            status_code=None,
            healthy=False,
            error=str(exc.reason),
        )
    except TimeoutError:
        return HealthResult(
            url=url,
            status_code=None,
            healthy=False,
            error="Request timed out",
        )


def check_all(urls: list[str], timeout: float = 5.0) -> list[HealthResult]:
    """Check all provided URLs sequentially and return their HealthResult objects."""
    return [check_endpoint(url, timeout=timeout) for url in urls]


def format_report(results: list[HealthResult]) -> str:
    """Format health check results into a readable multi-line report."""
    lines: list[str] = []
    healthy_count = 0

    for result in results:
        if result.healthy:
            healthy_count += 1
            lines.append(f"[UP]   {result.url} (HTTP {result.status_code})")
        elif result.status_code is not None:
            lines.append(
                f"[DOWN] {result.url} (HTTP {result.status_code} - {result.error})"
            )
        else:
            lines.append(f"[DOWN] {result.url} ({result.error})")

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
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point returning 0 if all endpoints are healthy, else 1."""
    args = parse_args(argv)
    results = check_all(args.urls, timeout=args.timeout)
    print(format_report(results))
    return 0 if all(item.healthy for item in results) else 1


if __name__ == "__main__":
    sys.exit(main())