import unittest
from unittest import mock
from types import SimpleNamespace

import crawler
from parsers import find_all_links
from tests.test_part4_crawler import FakeDB, START, BOOK1, OUTSIDE


SECOND_SITE = "https://quotes.toscrape.com/"


class TestCrawlerRules(unittest.TestCase):

    def run_crawl(self, site, seeds=None, limit=2000):

        settings = SimpleNamespace(
            start=START,
            start_urls=seeds or (START,),
            workers=1,
            max_pages=limit,
            delay=1.0
        )

        def fake_visit(url):
            if isinstance(site[url], Exception):
                raise site[url]

            return {
                "url": url,
                "status": 200,
                "title": "Test page",
                "text": "Test text",
                "links": site[url]
            }

        db = FakeDB()

        counts = {
            "pages": 0,
            "books": 0,
            "external": 0,
            "broken": 0
        }

        with mock.patch("crawler.CrawlSettings", return_value=settings), \
                mock.patch("crawler.visit", side_effect=fake_visit), \
                mock.patch("crawler.crawl_log"):

            crawler.crawl(db, counts)

        return db, counts

    def test_multiple_starting_sites(self):
        site = {
            START: [],
            SECOND_SITE: []
        }

        db, counts = self.run_crawl(
            site, seeds=(START, SECOND_SITE)
        )

        self.assertEqual(counts["pages"], 2)

    def test_follows_approved_site(self):
        site = {
            START: [SECOND_SITE],
            SECOND_SITE: []
        }

        db, counts = self.run_crawl(site)

        self.assertIn((SECOND_SITE, 200), db.pages)
        self.assertEqual(counts["external"], 0)

    def test_unapproved_site_not_visited(self):
        site = {
            START: [OUTSIDE]
        }

        db, counts = self.run_crawl(site)

        self.assertEqual(counts["pages"], 1)
        self.assertEqual(counts["external"], 1)
        self.assertIn((START, OUTSIDE), db.links)

    def test_every_link_occurrence_saved(self):
        site = {
            START: [BOOK1, BOOK1],
            BOOK1: [START]
        }

        db, counts = self.run_crawl(site)

        self.assertEqual(db.links.count((START, BOOK1)), 2)
        self.assertIn((BOOK1, START), db.links)
        self.assertEqual(counts["pages"], 2)

    def test_page_limit(self):
        urls = [
            START + "?page=" + str(i)
            for i in range(30)
        ]

        site = {START: urls}

        for url in urls:
            site[url] = []

        db, counts = self.run_crawl(site, limit=20)

        self.assertEqual(len(db.pages), 20)

    def test_failed_page_does_not_stop_crawl(self):
        site = {
            START: [BOOK1, SECOND_SITE],
            BOOK1: RuntimeError("Failed page"),
            SECOND_SITE: []
        }

        db, counts = self.run_crawl(site)

        self.assertEqual(counts["broken"], 1)
        self.assertEqual(counts["pages"], 2)

    def test_parser_preserves_duplicate_links(self):
        html = """
        <a href="/book">Book</a>
        <a href="/book">Same book</a>
        """

        links = find_all_links(html, START)

        self.assertEqual(len(links), 2)
        self.assertEqual(links[0], links[1])


if __name__ == "__main__":
    unittest.main(verbosity=2)