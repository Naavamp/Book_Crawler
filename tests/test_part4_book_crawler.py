"""Part 4 tests. Run from the repo folder:  python -m unittest tests/test_part4_book_crawler.py -v

These use a small fake site, a fake fetcher, fake parsers and a fake database,
so they work before parts 2, 3 and 5 are written."""
import unittest
from unittest import mock

import book_crawler

SITE = "http://books.toscrape.com/"
START = SITE + "index.html"
POETRY = SITE + "catalogue/category/books/poetry_23/index.html"
BOOK1 = SITE + "catalogue/book-one_1/index.html"
BOOK2 = SITE + "catalogue/book-two_2/index.html"
MISSING = SITE + "catalogue/missing.html"
OUTSIDE = "https://www.example.com/about"


def make_book(url, upc):
    return {
        "url": url, "upc": upc, "title": upc, "price": 1.0,
        "rating": 1, "in_stock": True, "category": "Poetry"
    }


# url -> (links on that page, book or None). A url not in here is a 404.
FAKE_SITE = {
    START: ([START, POETRY, BOOK1, OUTSIDE], None),
    POETRY: ([START, BOOK1, BOOK2], None),
    BOOK1: ([START, POETRY], make_book(BOOK1, "b1")),
    BOOK2: ([START, MISSING], make_book(BOOK2, "b2")),
}


class FakeFetcher:
    def fetch(self, url):
        if url in FAKE_SITE:
            return 200, url  # the "html" is just the url, for the fake parsers
        return 404, None


def fake_find_links(html, url):
    return list(FAKE_SITE[url][0])


def fake_read_book(html, url):
    return FAKE_SITE[url][1]


class FakeDB:
    def __init__(self):
        self.pages, self.links, self.books, self.commits = [], [], [], 0

    def save_page(self, url, status):
        self.pages.append((url, status))

    def save_link(self, from_url, to_url):
        self.links.append((from_url, to_url))

    def save_book(self, book):
        self.books.append(book)

    def count(self, table):
        return len(getattr(self, table))

    def commit(self):
        self.commits += 1


class CrawlerTest(unittest.TestCase):
    def setUp(self):
        patches = [
            mock.patch.object(book_crawler, "find_links", fake_find_links),
            mock.patch.object(book_crawler, "read_book", fake_read_book),
            mock.patch.object(book_crawler, "fetcher", FakeFetcher(), create=True),
            mock.patch.object(
                book_crawler, "make_fetcher",
                lambda url: FakeFetcher(), create=True
            )
        ]

        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def run_crawl(self):
        db = FakeDB()

        counts = book_crawler.crawl(
            db, {"pages": 0, "books": 0, "external": 0, "broken": 0}
        )

        return db, counts


class TestVisit(CrawlerTest):
    def test_book_page(self):
        self.assertEqual(
            book_crawler.visit(BOOK1),
            {
                "url": BOOK1,
                "status": 200,
                "links": [START, POETRY],
                "book": make_book(BOOK1, "b1")
            }
        )

    def test_missing_page(self):
        self.assertEqual(
            book_crawler.visit(MISSING),
            {
                "url": MISSING,
                "status": 404,
                "links": [],
                "book": None
            }
        )


class TestCrawl(CrawlerTest):
    def test_counts(self):
        db, counts = self.run_crawl()

        self.assertEqual(
            counts,
            {"pages": 4, "books": 2, "external": 1, "broken": 1},
            "start from CrawlSettings().start, and visit each page once"
        )

    def test_every_page_saved_once(self):
        db, counts = self.run_crawl()
        urls = [url for url, status in db.pages]

        self.assertEqual(
            len(urls), len(set(urls)),
            "a page was visited twice"
        )

        self.assertEqual(
            sorted(db.pages),
            sorted([
                (START, 200), (POETRY, 200), (BOOK1, 200),
                (BOOK2, 200), (MISSING, 404)
            ])
        )

    def test_books_saved(self):
        db, counts = self.run_crawl()

        self.assertEqual(
            sorted(b["upc"] for b in db.books),
            ["b1", "b2"]
        )

    def test_outside_page_not_visited(self):
        db, counts = self.run_crawl()

        self.assertNotIn(
            OUTSIDE,
            [url for url, status in db.pages]
        )

    def test_commits_at_the_end(self):
        db, counts = self.run_crawl()

        self.assertGreaterEqual(
            db.commits, 1,
            "call db.commit() so the rows are saved"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)