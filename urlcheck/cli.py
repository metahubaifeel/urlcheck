import argparse
import json
import sys
import time
from urllib.parse import urlparse, urlunparse

import httpx


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="urlcheck",
        description="Check a URL — status code, response time, redirects, and Content-Type.",
    )
    parser.add_argument("url", help="URL to check (auto-prepends https:// if no scheme)")
    parser.add_argument(
        "-t", "--timeout",
        type=float,
        default=30.0,
        help="Request timeout in seconds (default: 30)",
    )
    parser.add_argument(
        "-X", "--method",
        default="GET",
        help="HTTP method to use (default: GET)",
    )
    parser.add_argument(
        "--no-follow",
        action="store_true",
        help="Do not follow redirects; report the first response only",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output full result as JSON",
    )
    return parser.parse_args(argv)


def ensure_scheme(url: str) -> str:
    """Prepend https:// if the URL has no scheme."""
    parsed = urlparse(url)
    if not parsed.scheme:
        url = f"https://{url}"
    return url


def build_redirect_chain(transport: httpx.HTTPTransport, url: str, timeout: float) -> list[dict]:
    """Follow redirects manually, recording each hop."""
    chain: list[dict] = []
    current_url = url
    max_redirects = 20
    for _ in range(max_redirects):
        hop = {"url": current_url, "status_code": None}
        with httpx.Client(transport=transport, follow_redirects=False, timeout=timeout) as client:
            try:
                resp = client.get(current_url)
            except Exception as exc:
                hop["error"] = str(exc)
                chain.append(hop)
                return chain
            hop["status_code"] = resp.status_code
            chain.append(hop)
            if resp.status_code in (301, 302, 303, 307, 308):
                next_url = resp.headers.get("Location")
                if next_url:
                    current_url = httpx.URL(next_url)
                    if current_url.scheme and current_url.host:
                        continue
                    current_url = str(current_url)
                    continue
            break
    return chain


def run(args: argparse.Namespace) -> dict:
    url = ensure_scheme(args.url)
    transport = httpx.HTTPTransport()

    result: dict = {
        "input_url": args.url,
        "resolved_url": url,
        "method": args.method,
        "redirect_chain": [],
        "final_url": None,
        "status_code": None,
        "content_type": None,
        "response_time_ms": None,
        "error": None,
    }

    start = time.monotonic()

    try:
        with httpx.Client(
            transport=transport,
            follow_redirects=False,
            timeout=args.timeout,
        ) as client:
            # Build redirect chain manually
            current_url = url
            redirect_chain: list[dict] = []
            max_hops = 20

            for _ in range(max_hops):
                hop = {"url": current_url, "status_code": None}
                resp = client.request(args.method, current_url)
                hop["status_code"] = resp.status_code
                redirect_chain.append(hop)

                if args.no_follow:
                    break

                if resp.status_code in (301, 302, 303, 307, 308):
                    next_url = resp.headers.get("Location")
                    if next_url:
                        # Resolve relative redirects
                        current_url = str(httpx.URL(current_url).join(httpx.URL(next_url)))
                        continue
                break

            result["redirect_chain"] = redirect_chain
            result["final_url"] = str(resp.url) if hasattr(resp, "url") else current_url
            result["status_code"] = resp.status_code
            result["content_type"] = resp.headers.get("Content-Type", "unknown")

    except httpx.TimeoutException:
        result["error"] = f"Request timed out after {args.timeout}s"
    except httpx.RequestError as exc:
        result["error"] = str(exc)
    except Exception as exc:
        result["error"] = str(exc)

    elapsed = (time.monotonic() - start) * 1000
    result["response_time_ms"] = round(elapsed, 2)

    return result


def display(result: dict) -> None:
    """Print results in a human-readable format."""
    if result["error"]:
        print(f"Error: {result['error']}")
        return

    print(f"Response time : {result['response_time_ms']:.1f} ms")

    chain = result["redirect_chain"]
    if len(chain) > 1:
        parts = [f"{hop['url']} [{hop['status_code']}]" for hop in chain]
        print(f"Redirect chain: {' → '.join(parts)}")
        print(f"Final URL     : {chain[-1]['url']}")
    else:
        print(f"Final URL     : {chain[0]['url'] if chain else result['final_url']}")

    print(f"Status code   : {result['status_code']}")
    print(f"Content-Type  : {result['content_type']}")


def main() -> None:
    args = parse_args()
    result = run(args)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        display(result)

    # Exit 1 on error or 4xx/5xx
    if result["error"] or (result["status_code"] and result["status_code"] >= 400):
        sys.exit(1)


if __name__ == "__main__":
    main()
