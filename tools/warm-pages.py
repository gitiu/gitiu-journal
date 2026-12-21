"""Warm public journal routes from the calling region, without cache busters."""

import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.client import HTTPException, HTTPSConnection
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DNS_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
ROOT_URL = re.compile(rf"https://{DNS_LABEL}(?:\.{DNS_LABEL})+/?")
ROUTE = re.compile(r"/(?:(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.html)?")


def validate_origin(url):
    if not isinstance(url, str) or not ROOT_URL.fullmatch(url):
        raise ValueError(
            "homeUrl must be an HTTPS site root, such as https://owner.github.io"
        )
    return url.rstrip("/")


def site_origin():
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    return validate_origin(config.get("homeUrl"))


def routes():
    yield "/"
    yield "/tag.html"
    yield "/talk.html"
    yield "/link.html"
    yield "/about.html"
    for page in sorted(DOCS.glob("page[0-9]*.html")):
        yield "/" + page.name
    meta = json.loads((DOCS / "gitiu-post-meta.json").read_text(encoding="utf-8"))
    for item in meta.values():
        path = "/" + item.get("postUrl", "").lstrip("/")
        if path.startswith("/post/") and ROUTE.fullmatch(path):
            yield path


def warm(host, path, retry=True):
    headers = {"Accept-Encoding": "gzip", "Accept": "text/html"}
    try:
        start = time.monotonic()
        # Use the configured HTTPS host directly. A redirect does not send another request.
        with closing(HTTPSConnection(host, timeout=8)) as connection:
            connection.request("GET", path, headers=headers)
            with connection.getresponse() as response:
                elapsed = round((time.monotonic() - start) * 1000)
                if (
                    response.status != 200
                    or response.headers.get_content_type() != "text/html"
                    or not response.read()
                ):
                    raise ValueError(
                        f"Unexpected page response (HTTP {response.status})"
                    )
                return (
                    path,
                    response.headers.get("X-Cache", "unknown"),
                    response.headers.get("X-Served-By"),
                    elapsed,
                )
    except (OSError, ValueError, HTTPException) as exc:
        if retry:
            time.sleep(1)
            return warm(host, path, retry=False)
        return path, "error", str(exc), 0


def main():
    args = sys.argv[1:]
    if args == ["--origin"]:
        print(site_origin())
        return 0
    if args == ["--list"]:
        print(json.dumps(list(dict.fromkeys(routes()))))
        return 0
    if args:
        raise ValueError("Usage: warm-pages.py [--origin | --list]")

    origin = (
        validate_origin(os.environ["JOURNAL_ORIGIN"])
        if "JOURNAL_ORIGIN" in os.environ
        else site_origin()
    )
    host = origin.removeprefix("https://")
    paths = (
        json.loads(os.environ["JOURNAL_PATHS"])
        if "JOURNAL_PATHS" in os.environ
        else list(routes())
    )
    if not isinstance(paths, list) or not all(
        isinstance(path, str) and ROUTE.fullmatch(path) for path in paths
    ):
        raise ValueError("Expected a list of local journal paths")
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda path: warm(host, path), dict.fromkeys(paths)))
    for row in results:
        print(*row)
    return int(any(row[1] == "error" for row in results))


if __name__ == "__main__":
    sys.exit(main())
