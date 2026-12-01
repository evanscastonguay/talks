"""Builds and checks the published site: every talk's Attendee pages and Deck files.

Usage:
  python scripts/publish.py build <site folder> [--talks <folder>]
  python scripts/publish.py check <site folder> [--talks <folder>]

build writes each language's output folder (see build.py: the Attendee page
index.html, the PPTX, the full PDF and the light PDF) at the path of that
language's Attendee page address under SITE, from talks/<talk>/attendee-pages.json,
so https://evanscastonguay.github.io/talks/fr/ is <site>/fr/. The site root
gets an index.html that redirects to the first talk's English page, and the
French deck's old landing page (presentation/, where the hand-committed
French files were published until 2026-12) one that redirects to its French
page.

check exits 1, listing every problem, when a language's folder lacks one of
its files, or when the root page, an old landing page or an Attendee page
links to a file of the site that does not exist. Links outside the site are not followed. The Pages
workflow runs it on the built site, and again on the site Jekyll made.
"""
import argparse
import posixpath
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse

import build

SITE = "https://evanscastonguay.github.io/talks/"
TALKS = Path(__file__).resolve().parent.parent / "talks"
# Old site folders, from before each language had its own, that redirect to a
# language's Attendee page of the first talk: {folder: language}.
OLD_LANDING_PAGES = {"presentation": "fr"}

REDIRECT = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<meta http-equiv="refresh" content="0; url={href}">
<link rel="canonical" href="{address}">
<meta name="robots" content="noindex">
</head>
<body>
<p><a href="{href}">{title}</a></p>
</body>
</html>
"""


def talks(folder):
    """Every talk folder: those with an attendee-pages.json."""
    return sorted(p.parent for p in Path(folder).glob("*/attendee-pages.json"))


def folder_of(address):
    """The site folder an address is published at, for example "fr" for SITE + "fr/"."""
    if not address.startswith(SITE):
        raise ValueError(f"{address} is not under the site address {SITE}")
    return address[len(SITE):].strip("/")


def outputs(talk):
    """{language folder: [file names]} that one talk must publish."""
    names = ["index.html", f"{talk.name}.pptx", f"{talk.name}.pdf", f"{talk.name}-web.pdf"]
    return {folder_of(build.attendee_page(talk, lang)): names for lang in build.languages(talk)}


def build_site(out, talks_folder=TALKS):
    out = Path(out)
    all_talks = talks(talks_folder)
    for talk in all_talks:
        for lang in build.languages(talk):
            print(build.build_outputs(talk, lang, out / folder_of(build.attendee_page(talk, lang))))
    first = all_talks[0]
    home = build.attendee_page(first, build.languages(first)[0])
    (out / "index.html").write_text(REDIRECT.format(
        title="Solving problems with an AI agent", href=folder_of(home) + "/", address=home,
    ))
    # The French deck's old landing page, from before the languages had folders.
    for folder, lang in OLD_LANDING_PAGES.items():
        address = build.attendee_page(first, lang)
        (out / folder).mkdir(parents=True, exist_ok=True)
        (out / folder / "index.html").write_text(REDIRECT.format(
            title="Résoudre des problèmes avec un agent IA", address=address,
            href=posixpath.relpath(folder_of(address), folder) + "/",
        ))
    return out


class Links(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("href", "src") and value is not None:
                self.links.append(value)
        if tag == "meta" and dict(attrs).get("http-equiv", "").lower() == "refresh":
            content = dict(attrs).get("content", "")
            if "url=" in content:
                self.links.append(content.split("url=", 1)[1].strip())


def broken_links(site, page):
    """The links of one page (a path under site) to a file of the site that does not exist."""
    url = SITE + page
    broken = []
    for link in Links((Path(site) / page).read_text()).links:
        target, _ = urldefrag(urljoin(url, link))
        if not target.startswith(SITE) and urlparse(target).netloc:
            continue  # outside the site
        path = urlparse(target).path
        base = urlparse(SITE).path
        if not path.startswith(base):
            broken.append(link)
            continue
        rel = posixpath.normpath(path[len(base):]) if path[len(base):] else "."
        file = Path(site) / rel
        if path.endswith("/") or file.is_dir():
            file = file / "index.html"
        if not file.is_file():
            broken.append(link)
    return broken


def check_site(site, talks_folder=TALKS):
    """Every problem with a built site, as text lines; none when it is ready to publish."""
    site = Path(site)
    problems, pages = [], ["index.html"]
    if not (site / "index.html").is_file():
        problems.append("index.html (the site root) is missing")
        pages = []
    for talk in talks(talks_folder):
        for folder, names in outputs(talk).items():
            for name in names:
                if not (site / folder / name).is_file():
                    problems.append(f"{folder}/{name} is missing ({talk.name})")
            if (site / folder / "index.html").is_file():
                pages.append(f"{folder}/index.html")
    for folder in OLD_LANDING_PAGES:
        if (site / folder / "index.html").is_file():
            pages.append(f"{folder}/index.html")
        else:
            problems.append(f"{folder}/index.html (an old landing page) is missing")
    for page in pages:
        problems += [f"{page} links to {link}, which is not in the site" for link in broken_links(site, page)]
    return problems


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["build", "check"])
    parser.add_argument("site", type=Path)
    parser.add_argument("--talks", type=Path, default=TALKS)
    args = parser.parse_args(argv)
    if args.command == "build":
        try:
            build_site(args.site, args.talks)
        except build.BUILD_ERRORS as error:
            sys.exit(str(error))
        return 0
    problems = check_site(args.site, args.talks)
    for problem in problems:
        print(problem)
    print(f"{args.site}: {len(problems)} problem(s)." if problems else f"{args.site}: every output and link is there.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
