"""The check of the built pages' links to other sites, without the network."""
import socket
from contextlib import nullcontext
from types import SimpleNamespace
from urllib.error import HTTPError, URLError

import pytest

import check_links

SITE = "https://example.org/talks/"


@pytest.mark.parametrize("status", [200, 204, 301, 302, 429])
def test_an_answer_or_too_many_requests_is_live(status):
    assert check_links.verdict(status=status) == "live"


@pytest.mark.parametrize("status", [404, 410])
def test_not_found_is_broken(status):
    assert check_links.verdict(status=status) == "broken"


def test_a_name_that_does_not_resolve_is_broken():
    error = URLError(socket.gaierror(socket.EAI_NONAME, "nodename nor servname provided, or not known"))

    assert check_links.verdict(error=error) == "broken"


@pytest.mark.parametrize("status,error", [
    (500, None), (503, None), (403, None),
    (None, URLError(TimeoutError("timed out"))),
    (None, URLError(ConnectionResetError("reset"))),
])
def test_a_server_error_or_a_lost_connection_is_tried_again(status, error):
    assert check_links.verdict(status=status, error=error) == "retry"


def answers(*results):
    """A fetch that gives each result in turn: a status, or an exception to raise."""
    results, asked = list(results), []

    def fetch(url):
        asked.append(url)
        result = results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result
    fetch.asked = asked
    return fetch


def test_a_link_is_tried_again_until_it_answers():
    fetch = answers(503, URLError(TimeoutError("timed out")), 200)

    assert check_links.check("https://a.example/", fetch=fetch, attempts=3, wait=0) == ("live", "200")
    assert len(fetch.asked) == 3


def test_a_link_that_never_answers_is_broken_after_the_last_try():
    fetch = answers(503, 503, 503)

    assert check_links.check("https://a.example/", fetch=fetch, attempts=3, wait=0) == ("broken", "503")


def test_not_found_is_broken_at_once():
    fetch = answers(404)

    assert check_links.check("https://a.example/", fetch=fetch, attempts=3, wait=0) == ("broken", "404")
    assert len(fetch.asked) == 1


@pytest.mark.parametrize("url", [
    "https://www.linkedin.com/in/evanscastonguay/?trk=public_profile",
    "https://linkedin.com/in/evanscastonguay/",
    "https://ca.LinkedIn.com/in/evanscastonguay/",
])
def test_linkedin_bot_refusal_leaves_the_destination_unverified(url):
    assert check_links.check(
        url, fetch=answers(999), attempts=1, wait=0
    ) == ("restricted", "999")


@pytest.mark.parametrize("url", [
    "https://example.org/",
    "https://linkedin.com.example.org/",
    "https://notlinkedin.com/",
    "https://example.org/?next=https://linkedin.com/",
    "https://linkedin.com@example.org/",
])
def test_other_hosts_are_not_exempt_from_persistent_refusals(url):
    assert check_links.check(url, fetch=answers(999, 999), attempts=2, wait=0) == ("broken", "999")


@pytest.mark.parametrize("response,reason", [
    (404, "404"), (410, "410"),
    (URLError(socket.gaierror("name not known")), "name not known"),
])
def test_linkedin_missing_destinations_are_still_broken(response, reason):
    assert check_links.check(
        "https://www.linkedin.com/missing", fetch=answers(response), attempts=1, wait=0
    ) == ("broken", reason)


@pytest.mark.parametrize("other_status,exit_code,summary", [
    (200, 0, "1 live, 1 restricted/unverified, 0 broken link(s) to other sites."),
    (404, 1, "0 live, 1 restricted/unverified, 1 broken link(s) to other sites."),
])
def test_cli_reports_restricted_links_separately(
    tmp_path, monkeypatch, capsys, other_status, exit_code, summary
):
    (tmp_path / "index.html").write_text(
        '<a href="https://www.linkedin.com/in/evanscastonguay/">Profile</a>'
        '<a href="https://example.org/">Other site</a>'
    )

    def urlopen(request, timeout):
        if request.full_url == "https://www.linkedin.com/in/evanscastonguay/":
            raise HTTPError(request.full_url, 999, "Request denied", {}, None)
        return nullcontext(SimpleNamespace(status=other_status))

    monkeypatch.setattr(check_links, "urlopen", urlopen)

    assert check_links.main([str(tmp_path)]) == exit_code
    output = capsys.readouterr().out
    assert "restricted: https://www.linkedin.com/in/evanscastonguay/ (999)" in output
    assert summary in output
    if exit_code:
        assert "broken: https://example.org/ (404)\n  linked from index.html" in output
    assert "Every link to another site is live" not in output


def test_the_links_checked_are_those_to_other_sites(tmp_path):
    page = tmp_path / "fr" / "index.html"
    page.parent.mkdir()
    page.write_text(
        '<link rel="canonical" href="https://example.org/talks/fr/">'
        '<a href="../en/">English</a> <a href="deck.pdf">PDF</a> <a href="#top">top</a>'
        '<a href="mailto:someone@example.org">mail</a>'
        '<a href="https://github.com/evanscastonguay/skills#install">install</a>'
        '<a href="https://github.com/evanscastonguay/skills">repo</a>'
        '<img src="http://images.example/logo.png">'
    )

    links = check_links.external_links(tmp_path, SITE)

    assert links == {
        "https://github.com/evanscastonguay/skills": ["fr/index.html"],
        "http://images.example/logo.png": ["fr/index.html"],
    }
