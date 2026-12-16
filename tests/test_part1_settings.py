"""Part 1 tests. Run from the repo folder:  python -m unittest tests/test_part1_settings.py -v"""
import os
import unittest

from settings import CrawlSettings, make_fetcher


class TestCrawlSettings(unittest.TestCase):
    def test_same_object_every_time(self):
        self.assertIs(CrawlSettings(), CrawlSettings())

    def test_values(self):
        s = CrawlSettings()
        self.assertEqual(s.start, "https://books.toscrape.com/index.html")
        self.assertEqual(s.workers, 4)
        self.assertEqual(s.delay, 0.2)
        self.assertEqual(s.max_pages, 2000)
        self.assertTrue(s.db_file == os.getenv("DATABASE_URL"),
                        "db_file should match DATABASE_URL")

    def test_read_only(self):
        with self.assertRaises(AttributeError):
            CrawlSettings().workers = 10
        self.assertEqual(CrawlSettings().workers, 4)


class TestMakeFetcher(unittest.TestCase):
    def test_http_url_gets_http_fetcher(self):
        from fetch import HttpFetcher
        self.assertIsInstance(make_fetcher("https://books.toscrape.com/index.html"), HttpFetcher)

    def test_file_url_gets_file_fetcher(self):
        from fetch import FileFetcher
        self.assertIsInstance(make_fetcher("file:///C:/pages/index.html"), FileFetcher)


if __name__ == "__main__":
    unittest.main(verbosity=2)
