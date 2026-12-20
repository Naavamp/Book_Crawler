"""Part 2 tests. Run from the repo folder:  python -m unittest tests/test_part2_fetch.py -v

These tests don't use the network: they swap requests.get and time.sleep for fakes.
To also try the real site once, set LIVE=1 first
(PowerShell: $env:LIVE=1 ; Mac/Linux: LIVE=1 python -m unittest ...)."""
import os
import unittest
from pathlib import Path
from unittest import mock

import requests

import fetch
from fetch import FileFetcher, HttpFetcher

PAGES = Path(__file__).parent / "pages"


class FakeResponse:
    """Acts like a requests response. .text only comes out right if encoding was set to utf-8."""
    def __init__(self, status_code, body="<p>£51.77</p>"):
        self.status_code = status_code
        self.encoding = "ISO-8859-1"
        self._body = body

    @property
    def text(self):
        if self.encoding and self.encoding.lower().replace("_", "-") == "utf-8":
            return self._body
        return self._body.encode("utf-8").decode("latin-1")


class TestFileFetcher(unittest.TestCase):
    def test_existing_file(self):
        status, html = FileFetcher().fetch((PAGES / "book.html").resolve().as_uri())
        self.assertEqual(status, 200)
        self.assertIn("A Light in the Attic", html)
        self.assertIn("£51.77", html)

    def test_missing_file(self):
        self.assertEqual(FileFetcher().fetch((PAGES / "no_such_page.html").resolve().as_uri()), (404, None))


class TestHttpFetcher(unittest.TestCase):
    def setUp(self):
        for name in ("requests", "time"):
            if not hasattr(fetch, name):
                self.fail(f"fetch.py needs 'import {name}' at the top (step 1)")

    def test_page_found(self):
        with mock.patch("fetch.time.sleep"), \
             mock.patch("fetch.requests.get", return_value=FakeResponse(200)):
            self.assertEqual(HttpFetcher().fetch("https://books.toscrape.com/index.html"), (200, "<p>£51.77</p>"))

    def test_pound_sign_is_right(self):
        with mock.patch("fetch.time.sleep"), \
             mock.patch("fetch.requests.get", return_value=FakeResponse(200)):
            status, html = HttpFetcher().fetch("https://books.toscrape.com/index.html")
        self.assertNotIn("Â", html, "set response.encoding = 'utf-8' before reading response.text")

    def test_page_not_found(self):
        with mock.patch("fetch.time.sleep"), \
             mock.patch("fetch.requests.get", return_value=FakeResponse(404)):
            self.assertEqual(HttpFetcher().fetch("https://books.toscrape.com/nope.html"), (404, None))

    def test_retries_https_when_http_fails(self):
        response = FakeResponse(200)
        with mock.patch("fetch.time.sleep"), \
             mock.patch("fetch.requests.get", side_effect=[requests.ConnectionError("no answer"), response]) as get:
            self.assertEqual(HttpFetcher().fetch("http://books.toscrape.com/index.html"), (200, "<p>£51.77</p>"))
        self.assertEqual(
            [call.args[0] for call in get.call_args_list],
            ["http://books.toscrape.com/index.html", "https://books.toscrape.com/index.html"],
        )

    def test_retries_https_when_http_returns_error_status(self):
        with mock.patch("fetch.time.sleep"), \
             mock.patch("fetch.requests.get", side_effect=[FakeResponse(503), FakeResponse(200)]) as get:
            status, html = HttpFetcher().fetch("http://books.toscrape.com/index.html")
        self.assertEqual(status, 200)
        self.assertIn("£51.77", html)
        self.assertEqual(get.call_count, 2)

    def test_no_answer_at_all(self):
        with mock.patch("fetch.time.sleep"), \
             mock.patch("fetch.requests.get", side_effect=requests.ConnectionError("no answer")):
            self.assertEqual(HttpFetcher().fetch("https://books.toscrape.com/index.html"), (0, None))

    def test_waits_the_delay_first(self):
        with mock.patch("fetch.time.sleep") as sleep, \
             mock.patch("fetch.requests.get", return_value=FakeResponse(200)):
            HttpFetcher().fetch("https://books.toscrape.com/index.html")
        sleep.assert_called_once_with(0.2)

    @unittest.skipUnless(os.environ.get("LIVE"), "set LIVE=1 to try the real site")
    def test_real_site(self):
        status, html = HttpFetcher().fetch("https://books.toscrape.com/index.html")
        self.assertEqual(status, 200)
        self.assertIn("All products", html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
