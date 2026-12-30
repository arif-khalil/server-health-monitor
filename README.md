# Server Health Monitor

A lightweight, zero-dependency Python CLI utility for checking the HTTP availability and response latency of web endpoints.

## Project Structure

- `health_check.py` — Core endpoint checker with retry logic, latency measurement, and CLI entry point.
- `test_health_check.py` — Unit tests covering URL validation, HTTP responses, retries, and error handling.
- `README.md` — Setup, usage, and testing documentation.

## Requirements

- Python 3.9 or higher (uses the standard library only; no third-party packages required)

## Usage

Check one or more HTTP/HTTPS endpoints from the command line:

```bash
python3 health_check.py [https://example.com](https://example.com) [https://httpbin.org/status/200](https://httpbin.org/status/200)