import unittest
from unittest import mock

import requests

from fetch import HttpFetcher
from tests.test_part2_fetch import FakeResponse, allowed_robots


URL = "https://books.toscrape.com/index.html"


class TestRobotsSafety(unittest.TestCase):

    def setUp(self):
        HttpFetcher.robots_cache.clear()
        HttpFetcher.stopped_sites.clear()

    def tearDown(self):
        HttpFetcher.robots_cache.clear()
        HttpFetcher.stopped_sites.clear()

    def test_longer_crawl_delay(self):
        robots = FakeResponse(
            200,
            "User-agent: *\nDisallow:\nCrawl-delay: 5"
        )

        with mock.patch("fetch.time.sleep") as sleep, \
                mock.patch("fetch.requests.get", side_effect=[
                    robots,
                    FakeResponse(200)
                ]):

            HttpFetcher().fetch(URL)

        self.assertEqual(
            sleep.call_args_list,
            [mock.call(1.0), mock.call(5)]
        )

    def test_request_rate(self):
        robots = FakeResponse(
            200,
            "User-agent: *\nDisallow:\nRequest-rate: 2/10"
        )

        with mock.patch("fetch.time.sleep") as sleep, \
                mock.patch("fetch.requests.get", side_effect=[
                    robots,
                    FakeResponse(200)
                ]):

            HttpFetcher().fetch(URL)

        self.assertEqual(
            sleep.call_args_list,
            [mock.call(1.0), mock.call(5.0)]
        )

    def test_failed_robots_cached(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch(
                    "fetch.requests.get",
                    side_effect=requests.ConnectionError()
                ) as get:

            self.assertEqual(
                HttpFetcher().fetch(URL), (403, None)
            )

            self.assertEqual(
                HttpFetcher().fetch(URL), (403, None)
            )

        get.assert_called_once()

    def test_stops_after_429(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    FakeResponse(429)
                ]) as get:

            self.assertEqual(
                HttpFetcher().fetch(URL), (429, None)
            )

            self.assertEqual(
                HttpFetcher().fetch(URL), (403, None)
            )

        self.assertEqual(get.call_count, 2)

    def test_stops_after_503(self):
        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    FakeResponse(503)
                ]) as get:

            self.assertEqual(
                HttpFetcher().fetch(URL), (503, None)
            )

            self.assertEqual(
                HttpFetcher().fetch(URL), (403, None)
            )

        self.assertEqual(get.call_count, 2)

    def test_direct_unapproved_request(self):
        with mock.patch("fetch.requests.get") as get:

            with self.assertRaises(requests.RequestException):
                HttpFetcher().request_page(
                    "https://google.com/"
                )

        get.assert_not_called()

    def test_direct_request_respects_robots(self):
        robots = FakeResponse(
            200,
            "User-agent: *\nDisallow: /private"
        )

        with mock.patch("fetch.time.sleep"), \
                mock.patch(
                    "fetch.requests.get",
                    return_value=robots
                ) as get:

            with self.assertRaises(requests.RequestException):
                HttpFetcher().request_page(
                    "https://books.toscrape.com/private"
                )

        # Only robots.txt should have been requested.
        self.assertEqual(get.call_count, 1)

        self.assertEqual(
            get.call_args.args[0],
            "https://books.toscrape.com/robots.txt"
        )

    def test_robots_on_approved_non_starting_site(self):
        url = "https://realpython.github.io/fake-jobs/"

        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    FakeResponse(200)
                ]) as get:

            status, html = HttpFetcher().fetch(url)

        self.assertEqual(status, 200)

        requested_urls = [
            call.args[0] for call in get.call_args_list
        ]

        self.assertEqual(
            requested_urls,
            [
                "https://realpython.github.io/robots.txt",
                url
            ]
        )

    def test_stops_after_retry_after(self):
        response = FakeResponse(200)
        response.headers = {"Retry-After": "60"}

        with mock.patch("fetch.time.sleep"), \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    response
                ]) as get:

            status, html = HttpFetcher().fetch(URL)

            self.assertEqual(status, 200)

            self.assertEqual(
                HttpFetcher().fetch(URL), (403, None)
            )

        self.assertEqual(get.call_count, 2)

    def test_unsupported_robots_pattern_blocks_crawl(self):
        robots = FakeResponse(
            200,
            "User-agent: *\nDisallow: /*.pdf$"
        )

        with mock.patch("fetch.time.sleep"), \
                mock.patch(
                    "fetch.requests.get",
                    return_value=robots
                ) as get:

            self.assertEqual(
                HttpFetcher().fetch(URL), (403, None)
            )

        # Do not request a page when rules cannot be interpreted.
        self.assertEqual(get.call_count, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)