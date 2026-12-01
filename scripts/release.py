"""Builds the files of a release, and its notes: every talk's Deck files in every language.

Usage:
  python scripts/release.py build <assets folder> [--talks <folder>]
  python scripts/release.py notes <commit> [--talks <folder>]

build builds each language's output folder (see build.py) from the sources,
and writes its PPTX, full PDF and light PDF flat into the assets folder with
the language in the name:

  <talk>-<language>.pptx, <talk>-<language>.pdf, <talk>-<language>-web.pdf

so the newest copy of each is at
https://github.com/evanscastonguay/talks/releases/latest/download/<name>.
The Attendee pages are not released; the Pages workflow publishes them.
Fails, naming the problem, as build.py does (a missing translation, a stale
full PDF).

notes prints the release's notes (Markdown) for the files of one commit:
each language's files and its Attendee page, from attendee-pages.json.
"""
import argparse
import shutil
import sys
import tempfile
from pathlib import Path

import build
from publish import TALKS, talks

RELEASES = "https://github.com/evanscastonguay/talks/releases"


def asset_names(talk, lang):
    """{name in the output folder: name in the release} for one language of one talk."""
    name = Path(talk).name
    return {
        f"{name}.pptx": f"{name}-{lang}.pptx",
        f"{name}.pdf": f"{name}-{lang}.pdf",
        f"{name}-web.pdf": f"{name}-{lang}-web.pdf",
    }


def build_assets(out, talks_folder=TALKS):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for talk in talks(talks_folder):
            for lang in build.languages(talk):
                folder = build.build_outputs(talk, lang, Path(tmp) / talk.name / lang)
                for built, released in asset_names(talk, lang).items():
                    shutil.copyfile(folder / built, out / released)
                    print(out / released)
    return out


def notes(commit, talks_folder=TALKS):
    """The release notes: what the files are, then each language's files and Attendee page."""
    lines = [
        f"Every language's slides as of {commit[:7]}: the PowerPoint (.pptx), the full PDF (.pdf) "
        "and a lighter PDF for phones and browsers (-web.pdf). The language is in each name.",
        "",
    ]
    for talk in talks(talks_folder):
        for lang, address in build.attendee_pages(talk).items():
            files = ", ".join(f"`{name}`" for name in asset_names(talk, lang).values())
            lines.append(f"- {lang}: {files}. Attendee page: {address}")
    return "\n".join(lines) + "\n"


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["build", "notes"])
    parser.add_argument("target", help="the assets folder (build) or the commit (notes)")
    parser.add_argument("--talks", type=Path, default=TALKS)
    args = parser.parse_args(argv)
    if args.command == "notes":
        print(notes(args.target, args.talks), end="")
        return 0
    try:
        build_assets(Path(args.target), args.talks)
    except build.BUILD_ERRORS as error:
        sys.exit(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
