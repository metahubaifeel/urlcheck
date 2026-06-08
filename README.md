# urlcheck

A tiny CLI that tells you everything about a URL.

Made by Ethan Yeang. No fluff, just answers.

## Install

Requires Python ≥3.10 and [uv](https://docs.astral.sh/uv/).

```bash
uv venv && uv pip install -e . --python .venv/bin/python
```

## Usage

```bash
# Quick check on any URL — https is auto-added if you forget it
$ urlcheck example.com
Response time : 142.3 ms
Final URL     : https://example.com
Status code   : 200
Content-Type  : text/html; charset=UTF-8

# Follow redirects and see every hop
$ urlcheck http://github.com
Response time : 341.7 ms
Redirect chain: http://github.com [301] → https://github.com [200]
Final URL     : https://github.com
Status code   : 200
Content-Type  : text/html; charset=utf-8

# Stop at the first redirect instead of following through
$ urlcheck http://github.com --no-follow
Response time : 89.4 ms
Final URL     : http://github.com
Status code   : 301
Content-Type  : text/html

# Get machine-readable JSON for piping into other tools
$ urlcheck https://httpbin.org/status/404 --json
{
  "input_url": "https://httpbin.org/status/404",
  "resolved_url": "https://httpbin.org/status/404",
  "method": "GET",
  "redirect_chain": [
    {"url": "https://httpbin.org/status/404", "status_code": 404}
  ],
  "final_url": "https://httpbin.org/status/404",
  "status_code": 404,
  "content_type": "text/html; charset=utf-8",
  "response_time_ms": 203.45,
  "error": null
}

# Custom timeout and method
$ urlcheck https://api.example.com/health -t 5 -X HEAD
Response time : 27.8 ms
Final URL     : https://api.example.com/health
Status code   : 200
Content-Type  : application/json
```
