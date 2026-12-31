import unittest
from unittest import mock

from fetch import HttpFetcher


class TestFetchSafety(unittest.TestCase):

    def setUp(self):
        HttpFetcher.robots_cache.clear()

    def tearDown(self):
        HttpFetcher.robots_cache.clear()

    def assert_not_fetched(self, url):
        with mock.patch("fetch.requests.get") as get:
            result = HttpFetcher().fetch(url)

        self.assertEqual(result, (403, None))
        get.assert_not_called()

    def test_unapproved_website(self):
        self.assert_not_fetched(
            "https://google.com/"
        )

    def test_fake_approved_domain(self):
        self.assert_not_fetched(
            "https://books.toscrape.com.example.com/"
        )

    def test_blocked_book_title(self):
        self.assert_not_fetched(
            "https://books.toscrape.com/catalogue/the-sex-lives-of-cannibals_123/index.html"
        )

    def test_wikipedia_special_page(self):
        self.assert_not_fetched(
            "https://en.wikipedia.org/wiki/Special:Random"
        )

    def test_unapproved_webscraper_path(self):
        self.assert_not_fetched(
            "https://webscraper.io/pricing"
        )

    def test_unapproved_realpython_path(self):
        self.assert_not_fetched(
            "https://realpython.github.io/other-project/"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)