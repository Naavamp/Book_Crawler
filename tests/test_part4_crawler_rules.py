"""Team A crawl rules (task A2): robots.txt. Run from the repo folder:

    python -m unittest tests.test_crawler_rules -v

No network: robots.txt and every page come from fake fetchers.
"""
import os
import tempfile
import unittest
from unittest import mock

import crawler
from robots import RobotsRules
from tests.test_part4_crawler import (BOOK1, BOOK2, MISSING, POETRY, START, FAKE_SITE, FakeDB,
                                      fake_find_links, fake_read_page)

UA = "BookCrawlerClassProject/1.0 (school project)"
SITE_ROBOTS = "http://books.toscrape.com/robots.txt"


def fetcher_factory(robots=(404, None), pages=None, calls=None):
    """make_fetcher stand-in: robots.txt gives `robots`; pages come from `pages` (url -> links)."""
    pages = FAKE_SITE if pages is None else pages

    class Fetcher:
        def fetch(self, url):
            if calls is not None:
                calls.append(url)
            if url.endswith("/robots.txt"):
                return robots
            return (200, url) if url in pages else (404, None)

    return lambda url: Fetcher()


class TestRobotsRules(unittest.TestCase):
    def test_follows_disallow_lines(self):
        rules = RobotsRules(UA, fetcher_factory((200, "User-agent: *\nDisallow: /catalogue/category/\n")))
        self.assertFalse(rules.allowed(POETRY))
        self.assertTrue(rules.allowed(BOOK1))

    def test_rules_for_our_user_agent(self):
        text = "User-agent: BookCrawlerClassProject\nDisallow: /\n\nUser-agent: *\nDisallow:\n"
        rules = RobotsRules(UA, fetcher_factory((200, text)))
        self.assertFalse(rules.allowed(BOOK1))
        self.assertTrue(RobotsRules("SomeOtherBot", fetcher_factory((200, text))).allowed(BOOK1))

    def test_no_robots_file_allows_everything(self):
        self.assertTrue(RobotsRules(UA, fetcher_factory((404, None))).allowed(BOOK1))

    def test_no_answer_allows_everything(self):
        self.assertTrue(RobotsRules(UA, fetcher_factory((0, None))).allowed(BOOK1))

    def test_fetch_error_allows_everything(self):
        class Broken:
            def fetch(self, url):
                raise OSError("no network")
        self.assertTrue(RobotsRules(UA, lambda url: Broken()).allowed(BOOK1))

    def test_forbidden_robots_file_allows_nothing(self):
        for status in (401, 403):
            self.assertFalse(RobotsRules(UA, fetcher_factory((status, None))).allowed(BOOK1), status)

    def test_file_urls_are_always_allowed(self):
        calls = []
        rules = RobotsRules(UA, fetcher_factory((403, None), calls=calls))
        self.assertTrue(rules.allowed("file:///C:/pages/index.html"))
        self.assertEqual(calls, [], "file: pages have no robots.txt to fetch")

    def test_robots_file_read_once_per_site(self):
        calls = []
        rules = RobotsRules(UA, fetcher_factory((404, None), calls=calls))
        for url in (START, POETRY, BOOK1, BOOK2, "https://www.example.com/about"):
            rules.allowed(url)
        self.assertEqual(calls, [SITE_ROBOTS, "https://www.example.com/robots.txt"])


class CrawlTest(unittest.TestCase):
    """Runs the real crawl() on the fake site from tests/test_part4_crawler.py."""

    def setUp(self):
        self.old_dir = os.getcwd()
        self.folder = tempfile.TemporaryDirectory()
        os.chdir(self.folder.name)          # crawl_log.jsonl lands here, not in the project
        for p in (mock.patch("crawler.find_links", fake_find_links),
                  mock.patch("crawler.read_page", fake_read_page)):
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        os.chdir(self.old_dir)
        self.folder.cleanup()

    def crawl(self, robots, calls=None):
        with mock.patch("crawler.make_fetcher", fetcher_factory(robots, calls=calls)):
            db = FakeDB()
            counts = crawler.crawl(db, {"pages": 0, "external": 0, "broken": 0})
        return db, counts


class TestCrawlFollowsRobots(CrawlTest):
    def test_robots_disallowed_not_fetched(self):
        calls = []
        db, counts = self.crawl((200, "User-agent: *\nDisallow: /catalogue/category/\n"), calls)
        self.assertNotIn(POETRY, calls, "a disallowed page was fetched")
        self.assertNotIn(POETRY, [url for url, status in db.pages])
        self.assertEqual(counts["disallowed"], 1)

    def test_disallowed_link_is_still_saved(self):
        db, counts = self.crawl((200, "User-agent: *\nDisallow: /catalogue/category/\n"))
        self.assertIn((START, POETRY), db.links, "the link exists on the page even if we may not visit it")

    def test_no_robots_file_crawls_everything(self):
        db, counts = self.crawl((404, None))
        self.assertEqual(sorted(url for url, status in db.pages), sorted([START, POETRY, BOOK1, BOOK2, MISSING]))
        self.assertNotIn("disallowed", counts)

    def test_start_page_disallowed_crawls_nothing(self):
        calls = []
        db, counts = self.crawl((200, "User-agent: *\nDisallow: /\n"), calls)
        self.assertEqual(calls, [SITE_ROBOTS], "only robots.txt may be fetched")
        self.assertEqual(db.pages, [])
        self.assertEqual(counts, {"pages": 0, "external": 0, "broken": 0, "disallowed": 1})

    def test_robots_file_fetched_once(self):
        calls = []
        self.crawl((404, None), calls)
        self.assertEqual(calls.count(SITE_ROBOTS), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
