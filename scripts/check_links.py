"""Checks that every link from the built site's pages to another site is live.

Usage: python scripts/check_links.py <built site> [--talks <folder>]

Reads every HTML page of a site built by publish.py build and requests each
http or https address outside the site (the site's own addresses are
publish.py check's job), with a browser's user agent, since some sites turn
scripts away. An answer, or 429 Too Many Requests, is live. 404, 410 or a
name that does not resolve is broken at once. A server error, a refusal or a
lost connection is tried again, and broken if it lasts. LinkedIn's HTTP 999
bot refusal is restricted/unverified, not proof of a live or broken destination.
Exits 1 if any link is broken, listing the pages with it. Restricted links are
reported separately and do not fail the check. The Pages workflow runs it.
"""
import argparse
import socket
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.request import Request, urlopen

from publish import TALKS, Links, site_address

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
GONE = {404, 410}


def external_links(site, address):
    """{address outside the site: [pages linking to it]} for every HTML page of a built site."""
    site, found = Path(site), {}
    for page in sorted(site.rglob("*.html")):
        rel = page.relative_to(site).as_posix()
        for link in Links(page.read_text()).links:
            target, _ = urldefrag(urljoin(address + rel, link))
            if urlparse(target).scheme in ("http", "https") and not target.startswith(address):
                pages = found.setdefault(target, [])
                if rel not in pages:
                    pages.append(rel)
    return found


def verdict(status=None, error=None):
    """"live", "broken" or "retry", from an HTTP status or the error a request raised."""
    if status is not None:
        if status < 400 or status == 429:
            return "live"
        return "broken" if status in GONE else "retry"
    if isinstance(getattr(error, "reason", None), socket.gaierror):
        return "broken"  # the name does not resolve
    return "retry"


def fetch(url):
    """The HTTP status of a GET of url, redirects followed; raises URLError when there is none."""
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*;q=0.8"})
    try:
        with urlopen(request, timeout=30) as response:
            return response.status
    except HTTPError as error:
        return error.code


def check(url, fetch=fetch, attempts=4, wait=5):
    """(verdict, reason) for one link, trying again while the answer may change."""
    hostname = urlparse(url).hostname or ""
    for attempt in range(1, attempts + 1):
        try:
            status, error = fetch(url), None
            reason = str(status)
        except (URLError, OSError) as raised:
            status, error = None, raised
            reason = str(getattr(raised, "reason", raised))
        if status == 999 and (hostname == "linkedin.com" or hostname.endswith(".linkedin.com")):
            return "restricted", reason
        result = verdict(status, error)
        if result != "retry":
            return result, reason
        if attempt < attempts:
            time.sleep(wait * attempt)
    return "broken", reason


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("site", type=Path)
    parser.add_argument("--talks", type=Path, default=TALKS)
    args = parser.parse_args(argv)
    links = external_links(args.site, site_address(args.talks))
    counts = {"live": 0, "restricted": 0, "broken": 0}
    for url, pages in links.items():
        result, reason = check(url)
        counts[result] += 1
        print(f"{result}: {url} ({reason})")
        if result == "broken":
            print(f"  linked from {', '.join(pages)}")
    print(
        f"{counts['live']} live, {counts['restricted']} restricted/unverified, "
        f"{counts['broken']} broken link(s) to other sites."
    )
    return 1 if counts["broken"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
