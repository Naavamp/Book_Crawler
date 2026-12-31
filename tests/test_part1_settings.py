"""Part 1 tests. Run from the repo folder:
python -m unittest tests/test_part1_settings.py -v
"""

import os
import unittest

from settings import CrawlSettings, make_fetcher


class TestCrawlSettings(unittest.TestCase):

    def test_same_object_every_time(self):
        self.assertIs(CrawlSettings(), CrawlSettings())

    def test_values(self):
        s = CrawlSettings()

        self.assertEqual(s.start, "http://books.toscrape.com/index.html")
        self.assertEqual(s.workers, 1)
        self.assertEqual(s.delay, 1.0)
        self.assertEqual(s.max_pages, 2000)
        self.assertEqual(s.user_agent, "TouroMCON364Crawler")
        self.assertEqual(s.db_file, os.getenv("DATABASE_URL"))

    def test_start_urls(self):
        s = CrawlSettings()

        self.assertEqual(len(s.start_urls), 2)
        self.assertIn(
            "https://books.toscrape.com/index.html",
            s.start_urls
        )
        self.assertIn(
            "https://quotes.toscrape.com/",
            s.start_urls
        )

    def test_approved_hosts(self):
        s = CrawlSettings()

        self.assertIn("books.toscrape.com", s.approved_hosts)
        self.assertIn("quotes.toscrape.com", s.approved_hosts)
        self.assertIn("web-scraping.dev", s.approved_hosts)
        self.assertIn("scrapeme.live", s.approved_hosts)
        self.assertIn("en.wikipedia.org", s.approved_hosts)
        self.assertIn("webscraper.io", s.approved_hosts)
        self.assertIn("realpython.github.io", s.approved_hosts)
        self.assertNotIn("google.com", s.approved_hosts)

    def test_read_only(self):
        with self.assertRaises(AttributeError):
            CrawlSettings().workers = 10

        self.assertEqual(CrawlSettings().workers, 1)


class TestMakeFetcher(unittest.TestCase):

    def test_http_url_gets_http_fetcher(self):
        from fetch import HttpFetcher

        self.assertIsInstance(
            make_fetcher("https://books.toscrape.com/index.html"),
            HttpFetcher
        )

    def test_file_url_gets_file_fetcher(self):
        from fetch import FileFetcher

        self.assertIsInstance(
            make_fetcher("file:///C:/pages/index.html"),
            FileFetcher
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)