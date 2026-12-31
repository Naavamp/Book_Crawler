"""Part 4 tests. Run from the repo folder:  python -m unittest tests/test_part4_crawler.py -v

These use a small fake site, a fake fetcher, fake parsers and a fake database,
so they work before parts 2, 3 and 5 are written."""
import unittest
from unittest import mock
from types import SimpleNamespace

import crawler

SITE = "http://books.toscrape.com/"
START = SITE + "index.html"
POETRY = SITE + "catalogue/category/books/poetry_23/index.html"
BOOK1 = SITE + "catalogue/book-one_1/index.html"
BOOK2 = SITE + "catalogue/book-two_2/index.html"
MISSING = SITE + "catalogue/missing.html"
OUTSIDE = "https://www.example.com/about"


# url -> links on that page. A url not in here is a 404.
FAKE_SITE = {
    START: [START, POETRY, BOOK1, OUTSIDE],
    POETRY: [START, BOOK1, BOOK2],
    BOOK1: [START, POETRY],
    BOOK2: [START, MISSING],
}


def fake_settings():
    """Keeps the fake site independent of the real starting URLs."""
    return SimpleNamespace(
        start=START,
        start_urls=(START,),
        workers=1,
        max_pages=2000,
        delay=1.0
    )


class FakeFetcher:
    def fetch(self, url):
        if url in FAKE_SITE:
            return 200, url  # the "html" is just the url, for the fake parsers
        return 404, None


def fake_find_links(html, url):
    return list(FAKE_SITE[url])


def fake_read_page(html, url):
    return {"title": "title of " + url, "text": "text of " + url}


class FakeDB:
    def __init__(self):
        self.pages, self.links, self.titles, self.texts, self.commits = [], [], [], [], 0

    def save_page(self, url, status, title=None, text=None):
        self.pages.append((url, status))

    def save_link(self, from_url, to_url):
        self.links.append((from_url, to_url))

    def save_title(self, title):
        self.titles.append(title)

    def save_text(self, text):
        self.texts.append(text)

    def count(self, table):
        return len(getattr(self, table))

    def commit(self):
        self.commits += 1


class CrawlerTest(unittest.TestCase):
    def setUp(self):
        patches = [
            mock.patch.object(crawler, "find_links", fake_find_links),
            mock.patch.object(crawler, "read_page", fake_read_page),
            mock.patch.object(crawler, "make_fetcher", lambda url: FakeFetcher()),
            mock.patch.object(crawler, "CrawlSettings", side_effect=fake_settings)
        ]

        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def run_crawl(self):
        db = FakeDB()
        counts = crawler.crawl(
            db, {"pages": 0, "books": 0, "external": 0, "broken": 0}
        )
        return db, counts


class TestVisit(CrawlerTest):
    def test_found_page(self):
        self.assertEqual(
            crawler.visit(BOOK1),
            {"url": BOOK1, "status": 200, "links": [START, POETRY],
             "title": "title of " + BOOK1, "text": "text of " + BOOK1}
        )

    def test_missing_page(self):
        self.assertEqual(
            crawler.visit(MISSING),
            {"url": MISSING, "status": 404, "links": [],
             "title": None, "text": None}
        )


class TestCrawl(CrawlerTest):
    def test_counts(self):
        db, counts = self.run_crawl()
        self.assertEqual(
            counts,
            {"pages": 4, "books": 0, "external": 1, "broken": 1},
            "start from the configured fake site, and visit each page once"
        )

    def test_every_page_saved_once(self):
        db, counts = self.run_crawl()
        urls = [url for url, status in db.pages]
        self.assertEqual(len(urls), len(set(urls)), "a page was visited twice")

        self.assertEqual(
            sorted(db.pages),
            sorted([
                (START, 200), (POETRY, 200), (BOOK1, 200),
                (BOOK2, 200), (MISSING, 404)
            ])
        )

    def test_title_and_text_saved_for_each_page(self):
        db, counts = self.run_crawl()
        found = [START, POETRY, BOOK1, BOOK2]

        self.assertEqual(
            sorted(db.titles),
            sorted("title of " + url for url in found)
        )

        self.assertEqual(
            sorted(db.texts),
            sorted("text of " + url for url in found)
        )

    def test_outside_page_not_visited(self):
        db, counts = self.run_crawl()
        self.assertNotIn(OUTSIDE, [url for url, status in db.pages])

    def test_commits_at_the_end(self):
        db, counts = self.run_crawl()
        self.assertGreaterEqual(
            db.commits, 1, "call db.commit() so the rows are saved"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)