import unittest
from unittest import mock
from concurrent.futures import ThreadPoolExecutor
import threading

from fetch import HttpFetcher
from settings import CrawlSettings
from tests.test_part2_fetch import FakeResponse, allowed_robots


class TestRateLimit(unittest.TestCase):

    def setUp(self):
        HttpFetcher.robots_cache.clear()
        HttpFetcher.stopped_sites.clear()

    def tearDown(self):
        HttpFetcher.robots_cache.clear()
        HttpFetcher.stopped_sites.clear()

    def test_same_site_shares_lock(self):
        first = HttpFetcher().get_site_lock(
            "https://books.toscrape.com/index.html"
        )

        second = HttpFetcher().get_site_lock(
            "https://books.toscrape.com/catalogue/"
        )

        self.assertIs(first, second)

    def test_different_sites_have_different_locks(self):
        fetcher = HttpFetcher()

        first = fetcher.get_site_lock(
            "https://books.toscrape.com/"
        )

        second = fetcher.get_site_lock(
            "https://quotes.toscrape.com/"
        )

        self.assertIsNot(first, second)

    def test_http_and_https_share_lock(self):
        fetcher = HttpFetcher()

        self.assertIs(
            fetcher.get_site_lock(
                "http://books.toscrape.com/"
            ),
            fetcher.get_site_lock(
                "https://books.toscrape.com/"
            )
        )

    def test_requests_wait(self):
        with mock.patch("fetch.time.sleep") as sleep, \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    FakeResponse(200)
                ]) as get:

            HttpFetcher().request_page(
                "https://books.toscrape.com/"
            )

        # Wait before requesting robots.txt and before requesting the page.
        delay = max(1.0, CrawlSettings().delay)

        self.assertEqual(
            sleep.call_args_list,
            [mock.call(delay), mock.call(delay)]
        )

        self.assertEqual(get.call_count, 2)

    def test_same_site_requests_are_serialized(self):
        active = 0
        maximum = 0
        guard = threading.Lock()
        barrier = threading.Barrier(2)

        def respond(url, **kwargs):
            nonlocal active, maximum

            with guard:
                active += 1
                maximum = max(maximum, active)

            threading.Event().wait(0.05)

            with guard:
                active -= 1

            if url.endswith("/robots.txt"):
                return allowed_robots()

            return FakeResponse(200)

        def worker():
            barrier.wait()

            HttpFetcher().request_page(
                "https://books.toscrape.com/"
            )

        with mock.patch("fetch.time.sleep"), \
                mock.patch(
                    "fetch.requests.get",
                    side_effect=respond
                ) as get:

            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(worker)
                second = pool.submit(worker)

                first.result()
                second.result()

        self.assertEqual(maximum, 1)

        # One robots.txt request and two page requests.
        self.assertEqual(get.call_count, 3)

    def test_minimum_one_second_delay(self):
        with mock.patch.object(CrawlSettings, "delay", 0.2), \
                mock.patch("fetch.time.sleep") as sleep, \
                mock.patch("fetch.requests.get", side_effect=[
                    allowed_robots(),
                    FakeResponse(200)
                ]):

            HttpFetcher().request_page(
                "https://books.toscrape.com/"
            )

        self.assertEqual(
            sleep.call_args_list,
            [mock.call(1.0), mock.call(1.0)]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)