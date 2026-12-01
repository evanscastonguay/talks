"""Checks that every link of the repository's Markdown docs points at a file that exists.

Usage: python scripts/check_docs.py <built site> [--repo <folder>]

Every *.md file of the repository (outside tests/) is read, and each of its
Markdown links must point at:

- a file or folder of the repository, for a relative link;
- a file of the built site (from publish.py build), for a link under the site
  address (see publish.site_address), https://evanscastonguay.github.io/talks/;
- a file every release has (see release.py), for a link to
  https://github.com/evanscastonguay/talks/releases/latest/download/<name>.

Other links (other sites, anchors) are not followed. Exits 1, listing every
broken link, so a link to a retired file never ships. The Pages workflow
runs it.
"""
import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urldefrag, urlparse

import build
from publish import site_address, talks
from release import RELEASES, asset_names

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
DOWNLOAD = RELEASES + "/latest/download/"


def released(talks_folder):
    return {name for talk in talks(talks_folder) for lang in build.languages(talk)
            for name in asset_names(talk, lang).values()}


def docs(repo):
    return sorted(p for p in repo.rglob("*.md")
                  if p.relative_to(repo).parts[0] not in ("tests", ".git", "_site", "node_modules"))


def in_site(site, path):
    file = site / path
    if path.endswith("/") or path == "" or file.is_dir():
        file = file / "index.html"
    return file.is_file()


def broken_links(site, repo=ROOT):
    site, repo = Path(site), Path(repo)
    assets, address = released(repo / "talks"), site_address(repo / "talks")
    problems = []
    for doc in docs(repo):
        for link in LINK.findall(doc.read_text()):
            target, _ = urldefrag(link)
            if not target:
                continue
            if target.startswith(DOWNLOAD):
                ok = target[len(DOWNLOAD):] in assets
            elif target.startswith(address) or target + "/" == address:
                ok = in_site(site, unquote(target[len(address):]))
            elif urlparse(target).scheme or target.startswith("//"):
                continue
            else:
                ok = (doc.parent / unquote(target)).exists()
            if not ok:
                problems.append(f"{doc.relative_to(repo)} links to {link}, which does not exist")
    return problems


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("site", type=Path)
    parser.add_argument("--repo", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    problems = broken_links(args.site, args.repo)
    for problem in problems:
        print(problem)
    print(f"{len(problems)} broken link(s) in the docs." if problems else "Every link of the docs is there.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
