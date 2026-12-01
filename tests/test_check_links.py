"""The check of the built pages' links to other sites, without the network."""
import socket
from urllib.error import URLError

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
