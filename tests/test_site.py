"""The published site: every language's folder at its Attendee page address, and the checks the Pages workflow runs."""
import json
import re
import shutil
import subprocess
import sys
from urllib.parse import urlparse

import pytest
from conftest import ROOT

import build
import publish as publish_module

TALK = ROOT / "talks" / "solving-problems-with-an-ai-agent"
NAMES = ["index.html", f"{TALK.name}.pptx", f"{TALK.name}.pdf", f"{TALK.name}-web.pdf"]


def publish(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "publish.py"), *map(str, args)],
        capture_output=True, text=True,
    )


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site") / "site"
    result = publish("build", out)
    assert result.returncode == 0, result.stderr
    return out


@pytest.fixture
def copy(site, tmp_path):
    """A copy of the built site to break."""
    return shutil.copytree(site, tmp_path / "site")


def test_each_language_is_published_at_its_attendee_page_address(site):
    assert urlparse(build.attendee_pages(TALK)["en"]).path == "/talks/en/"
    assert urlparse(build.attendee_pages(TALK)["fr"]).path == "/talks/fr/"
    for lang in ("en", "fr"):
        assert sorted(f.name for f in (site / lang).iterdir()) == sorted(NAMES)


def test_the_site_root_redirects_to_the_english_page(site):
    root = (site / "index.html").read_text()

    assert '<meta http-equiv="refresh" content="0; url=en/">' in root
    assert 'href="en/"' in root


def test_the_built_site_passes_the_check(site):
    result = publish("check", site)

    assert result.returncode == 0, result.stdout + result.stderr


def test_the_check_fails_on_a_link_to_a_file_that_does_not_exist(copy):
    page = copy / "fr" / "index.html"
    page.write_text(page.read_text().replace(f'href="{TALK.name}.pptx"', 'href="slides.pptx"'))

    result = publish("check", copy)

    assert result.returncode == 1
    assert "fr/index.html" in result.stdout and "slides.pptx" in result.stdout


def test_the_check_fails_on_a_link_to_a_language_that_is_not_there(copy):
    page = copy / "en" / "index.html"
    page.write_text(page.read_text().replace('href="../fr/"', 'href="../de/"'))

    result = publish("check", copy)

    assert result.returncode == 1
    assert "en/index.html" in result.stdout and "../de/" in result.stdout


def test_the_old_landing_page_of_the_french_deck_redirects_to_the_french_page(site):
    old = (site / "presentation" / "index.html").read_text()

    assert '<meta http-equiv="refresh" content="0; url=../fr/">' in old
    assert '<link rel="canonical" href="https://evanscastonguay.github.io/talks/fr/">' in old
    assert sorted(p.name for p in (site / "presentation").iterdir()) == ["index.html"]


def title(page):
    return re.search(r"<title>([^<]*)</title>", page.read_text()).group(1)


@pytest.mark.parametrize("redirect,lang", [("index.html", "en"), ("presentation/index.html", "fr")])
def test_a_redirect_has_the_title_of_the_page_it_opens(site, redirect, lang):
    assert title(site / redirect) == title(site / lang / "index.html")


def test_the_check_fails_when_the_old_landing_page_leads_nowhere(copy):
    shutil.rmtree(copy / "fr")

    result = publish("check", copy)

    assert result.returncode == 1
    assert "presentation/index.html links to ../fr/" in result.stdout


def test_the_check_fails_when_a_language_lacks_an_output(copy):
    (copy / "fr" / f"{TALK.name}-web.pdf").unlink()

    result = publish("check", copy)

    assert result.returncode == 1
    assert f"fr/{TALK.name}-web.pdf" in result.stdout


def test_the_site_address_is_the_folder_holding_every_attendee_page(tmp_path):
    talk = tmp_path / "talks" / "a-talk"
    talk.mkdir(parents=True)
    (talk / "addresses.json").write_text(json.dumps({
        lang: {"attendee page": f"https://example.org/slides/{lang}/", "walkthrough": "https://example.org/try",
               "ghostype": "https://example.org/ghostype"}
        for lang in ("en", "de")
    }))

    assert publish_module.site_address() == "https://evanscastonguay.github.io/talks/"
    assert publish_module.site_address(tmp_path / "talks") == "https://example.org/slides/"
