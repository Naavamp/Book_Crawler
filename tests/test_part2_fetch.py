"""Part 2 tests for FileFetcher and HttpFetcher.

These tests use mocked requests and do not contact real websites
unless LIVE=1 is explicitly enabled.
"""

import os
import unittest
from pathlib import Path
from unittest import mock

import requests

from fetch import FileFetcher, HttpFetcher
from settings import CrawlSettings

PAGES = Path(__file__).parent / "pages"

URL = "https://books.toscrape.com/index.html"
ROBOTS_URL = "https://books.toscrape.com/robots.txt"


class FakeResponse:
    def __init__(self, status_code, body="<p>£51.77</p>"):
        self.status_code = status_code
        self.encoding = "ISO-8859-1"
        self._body = body

    @property
    def text(self):
        if self.encoding and self.encoding.lower().replace("_", "-") == "utf-8":
            return self._body
        return self._body.encode("utf-8").decode("latin-1")


def allowed_robots():
    return FakeResponse(200, "User-agent: *\nDisallow:")


class TestFileFetcher(unittest.TestCase):

    def test_existing_file(self):
        status, html = FileFetcher().fetch(
            (PAGES / "book.html").resolve().as_uri()
        )
        self.assertEqual(status, 200)
        self.assertIn("A Light in the Attic", html)
        self.assertIn("£51.77", html)

    def test_missing_file(self):
        self.assertEqual(
            FileFetcher().fetch(
                (PAGES / "no_such_page.html").resolve().as_uri()
            ),
            (404, None)
        )


class TestHttpFetcher(unittest.TestCase):

    def setUp(self):
        HttpFetcher.robots_cache.clear()
        HttpFetcher.stopped_sites.clear()

    def tearDown(self):
        HttpFetcher.robots_cache.clear()
        HttpFetcher.stopped_sites.clear()

    def test_page_found(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    FakeResponse(200)
                ]):
            self.assertEqual(
                HttpFetcher().fetch(URL),
                (200, "<p>£51.77</p>")
            )

    def test_pound_sign_is_right(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    FakeResponse(200)
                ]):
            status, html = HttpFetcher().fetch(URL)

        self.assertEqual(status, 200)
        self.assertIn("£51.77", html)
        self.assertNotIn("Â", html)

    def test_page_not_found(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    FakeResponse(404)
                ]):
            self.assertEqual(
                HttpFetcher().fetch(URL),
                (404, None)
            )

    def test_no_answer_at_all(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    requests.ConnectionError("no answer")
                ]):
            self.assertEqual(
                HttpFetcher().fetch(URL),
                (0, None)
            )

    def test_no_automatic_protocol_switch(self):
        url = "http://books.toscrape.com/index.html"

        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    requests.ConnectionError("no answer")
                ]) as get:
            self.assertEqual(
                HttpFetcher().fetch(url),
                (0, None)
            )

        self.assertEqual(
            [call.args[0] for call in get.call_args_list],
            [
                "http://books.toscrape.com/robots.txt",
                url
            ]
        )

    def test_error_status_no_retry(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    FakeResponse(503)
                ]) as get:
            self.assertEqual(
                HttpFetcher().fetch(URL),
                (503, None)
            )

        self.assertEqual(get.call_count, 2)

    def test_waits_the_delay_first(self):
        delay = CrawlSettings().delay

        with mock.patch("fetch.time.sleep") as sleep, \
                mock.patch("fetch.requests.get") as get:

            def respond(url, **kwargs):
                self.assertGreaterEqual(
                    sleep.call_count,
                    get.call_count
                )

                if url == ROBOTS_URL:
                    return allowed_robots()

                return FakeResponse(200)

            get.side_effect = respond
            HttpFetcher().fetch(URL)

        self.assertGreaterEqual(delay, 1.0)
        self.assertEqual(
            sleep.call_args_list,
            [mock.call(delay), mock.call(delay)]
        )

    def test_robots_disallowed_not_fetched(self):
        robots = FakeResponse(
            200,
            "User-agent: *\nDisallow: /private/"
        )

        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", return_value=robots) as get:
            result = HttpFetcher().fetch(
                "https://books.toscrape.com/private/page.html"
            )

        self.assertEqual(result, (403, None))
        self.assertEqual(get.call_count, 1)
        self.assertEqual(get.call_args.args[0], ROBOTS_URL)

    def test_robots_unavailable(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch(
                    "fetch.requests.get",
                    side_effect=requests.ConnectionError("no answer")
                ) as get:
            self.assertEqual(
                HttpFetcher().fetch(URL),
                (403, None)
            )

        self.assertEqual(get.call_count, 1)

    def test_robots_server_error(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch(
                    "fetch.requests.get",
                    return_value=FakeResponse(503)
                ) as get:
            self.assertEqual(
                HttpFetcher().fetch(URL),
                (403, None)
            )

        self.assertEqual(get.call_count, 1)

    def test_robots_not_found(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    FakeResponse(404),
                    FakeResponse(200)
                ]):
            self.assertEqual(
                HttpFetcher().fetch(URL),
                (200, "<p>£51.77</p>")
            )

    def test_robots_cache(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    FakeResponse(200),
                    FakeResponse(200)
                ]) as get:

            HttpFetcher().fetch(URL)
            HttpFetcher().fetch(URL)

        self.assertEqual(
            [call.args[0] for call in get.call_args_list],
            [ROBOTS_URL, URL, URL]
        )

    def test_user_agent_sent(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    FakeResponse(200)
                ]) as get:
            HttpFetcher().fetch(URL)

        for call in get.call_args_list:
            self.assertEqual(
                call.kwargs["headers"]["User-Agent"],
                CrawlSettings().user_agent
            )

    def test_redirects_disabled(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    FakeResponse(302)
                ]) as get:
            self.assertEqual(
                HttpFetcher().fetch(URL),
                (302, None)
            )

        self.assertEqual(get.call_count, 2)

        for call in get.call_args_list:
            self.assertFalse(call.kwargs["allow_redirects"])

    @unittest.skipUnless(
        os.environ.get("LIVE"),
        "set LIVE=1 to try the real site"
    )
    def test_real_site(self):
        status, html = HttpFetcher().fetch(URL)
        self.assertEqual(status, 200)
        self.assertIn("All products", html)


if __name__ == "__main__":
    unittest.main(verbosity=2)