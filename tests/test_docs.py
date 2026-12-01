"""The repository's docs link only to files that exist: in the repository, on the built site, or in the release.

And today's French files are published nowhere: they stay only as test fixtures.
"""
import hashlib
import shutil
import subprocess
import sys

import pytest
from conftest import FIXTURES, ROOT
from test_site import site  # noqa: F401  (the built site, once per module)

OLD = "resoudre-des-problemes-avec-un-agent-ia-evans-castonguay"


def check_docs(site, repo=ROOT):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_docs.py"), str(site), "--repo", str(repo)],
        capture_output=True, text=True,
    )


@pytest.fixture
def repo(tmp_path):
    """A copy of the repository, without its history and tests, to break."""
    return shutil.copytree(ROOT, tmp_path / "repo", ignore=shutil.ignore_patterns(".git", "tests", "__pycache__"))


def test_every_link_of_the_docs_is_there(site):  # noqa: F811
    result = check_docs(site)

    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("link", [
    f"presentation/{OLD}.pptx",
    f"https://evanscastonguay.github.io/talks/presentation/{OLD}-web.pdf",
    f"https://github.com/evanscastonguay/talks/releases/latest/download/{OLD}.pdf",
])
def test_a_link_to_a_retired_file_fails_the_check(site, repo, link):  # noqa: F811
    readme = repo / "README.md"
    readme.write_text(readme.read_text() + f"\n[old slides]({link})\n")

    result = check_docs(site, repo)

    assert result.returncode == 1
    assert f"README.md links to {link}" in result.stdout


def test_the_readmes_link_both_attendee_pages_and_the_latest_release():
    for readme in (ROOT / "README.md", ROOT / "talks" / "solving-problems-with-an-ai-agent" / "README.md"):
        text = readme.read_text()
        assert "https://evanscastonguay.github.io/talks/en/" in text, readme
        assert "https://evanscastonguay.github.io/talks/fr/" in text, readme
        assert "https://github.com/evanscastonguay/talks/releases/latest" in text, readme


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_todays_french_files_are_kept_only_as_test_fixtures(site):  # noqa: F811
    presented = {sha(FIXTURES / f"presented-fr-2026-12-01.{ext}") for ext in ("pptx", "pdf")}
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()

    copies = [p for p in tracked if not p.startswith("tests/fixtures/") and (ROOT / p).is_file()
              and (ROOT / p).suffix in (".pptx", ".pdf") and sha(ROOT / p) in presented]
    published = [p for p in site.rglob("*") if p.is_file() and sha(p) in presented]

    assert copies == []
    assert published == []
    assert not (ROOT / "presentation").exists()
