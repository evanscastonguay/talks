"""The release: every language's Deck files, with the language in each name, and what makes one."""
import json
import re
import subprocess
import sys

import pymupdf
import pytest
import yaml
from conftest import ROOT
from test_build_qr import ATTENDEE_PAGES, WALKTHROUGHS
from test_pdfs import page_pixels, qr_codes_left_to_right

TALK = "solving-problems-with-an-ai-agent"
ASSETS = sorted(
    f"{TALK}-{lang}{suffix}" for lang in ("en", "fr") for suffix in (".pptx", ".pdf", "-web.pdf")
)


def release(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "release.py"), *map(str, args)],
        capture_output=True, text=True,
    )


@pytest.fixture(scope="module")
def assets(tmp_path_factory):
    out = tmp_path_factory.mktemp("release") / "assets"
    result = release("build", out)
    assert result.returncode == 0, result.stderr
    return out


def test_the_release_holds_every_languages_pptx_full_pdf_and_light_pdf_named_by_language(assets):
    assert sorted(f.name for f in assets.iterdir()) == ASSETS


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_the_released_pdfs_open_on_their_languages_attendee_page_and_close_on_its_walkthrough(assets, lang):
    for name in (f"{TALK}-{lang}.pdf", f"{TALK}-{lang}-web.pdf"):
        with pymupdf.open(assets / name) as doc:
            assert len(doc) == 32
            assert qr_codes_left_to_right(page_pixels(doc, 0, 2752)) == [ATTENDEE_PAGES[lang]], name
            assert qr_codes_left_to_right(page_pixels(doc, 31, 2752)) == [WALKTHROUGHS[lang]], name


WORKFLOW = ROOT / ".github" / "workflows" / "release-slides.yml"


def github_glob(pattern):
    """A GitHub Actions path filter pattern as a regular expression: * stays within a folder, ** crosses them."""
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out + r"\Z")


def workflow():
    return yaml.safe_load(WORKFLOW.read_text())


def releases_on_main(path):
    """Whether a push to main changing this one file runs the release workflow."""
    push = workflow()[True]["push"]  # YAML reads the key "on" as true
    if push.get("branches") != ["main"]:
        return False
    matched = False
    for pattern in push["paths"]:  # GitHub: the last pattern that matches decides
        if github_glob(pattern.lstrip("!")).match(path):
            matched = not pattern.startswith("!")
    return matched


T = f"talks/{TALK}"


@pytest.mark.parametrize("path", [
    f"{T}/deck.pptx",
    f"{T}/addresses.json",
    f"{T}/translations/fr/deck.json",
    f"{T}/translations/fr/pictures/image2.png",
    f"{T}/pdf/en/{TALK}.pdf",
    f"{T}/pdf/fr/{TALK}.pdf",
    "talks/another-talk/translations/de/deck.json",
])
def test_a_change_to_a_source_translation_picture_or_full_pdf_on_main_releases(path):
    assert releases_on_main(path)


@pytest.mark.parametrize("path", [
    "README.md",
    f"{T}/README.md",
    f"{T}/page.html",
    f"{T}/translations/fr/page.json",
    "scripts/build.py",
    "tests/fixtures/presented-fr-2026-12-01.pptx",
    "training/03-define.md",
    "talk.md",
    ".github/workflows/release-slides.yml",
])
def test_other_changes_on_main_do_not_release(path):
    assert not releases_on_main(path)


def test_only_main_publishes_and_pull_requests_build_the_assets():
    steps = workflow()["jobs"]["release"]["steps"]
    publish = steps[-1]

    assert "pull_request" in workflow()[True]
    assert any("scripts/release.py build" in step.get("run", "") for step in steps[:-1])
    assert publish["name"] == "Publish the release"
    assert publish["if"].startswith("github.ref == 'refs/heads/main' && (github.event_name == 'push' ")


def test_the_release_notes_name_each_languages_attendee_page_from_its_addresses(tmp_path):
    talk = tmp_path / "talks" / TALK
    talk.mkdir(parents=True)
    (talk / "addresses.json").write_text(json.dumps({
        lang: {"attendee page": f"https://example.org/{lang}/", "walkthrough": f"https://example.org/try-{lang}",
               "ghostype": "https://example.org/ghostype"}
        for lang in ("en", "fr", "de")
    }))

    result = release("notes", "0123456789abcdef", "--talks", tmp_path / "talks")

    assert result.returncode == 0, result.stderr
    assert "0123456" in result.stdout and "01234567" not in result.stdout
    for lang in ("en", "fr", "de"):
        assert f"`{TALK}-{lang}.pdf`" in result.stdout
        assert f"https://example.org/{lang}/" in result.stdout


def test_the_published_release_takes_its_notes_from_the_script():
    publish = workflow()["jobs"]["release"]["steps"][-1]["run"]

    assert "scripts/release.py notes" in publish and "--notes-file" in publish
    assert "evanscastonguay.github.io" not in WORKFLOW.read_text()
