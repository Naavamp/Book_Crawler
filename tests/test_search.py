"""Team C tests. Run from the repo folder:  python -m unittest tests/test_search.py -v

The search() tests with a fake database need no Postgres.
The search() tests with GeneralDB need TEST_DATABASE_URL. Use a separate, empty
test database: GeneralDB drops its tables when it opens, so any data in it is lost.

    PowerShell:  $env:TEST_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/books_test"
    Mac/Linux:   export TEST_DATABASE_URL="postgresql://postgres:postgres@localhost:5432/books_test"

Without TEST_DATABASE_URL the GeneralDB tests are skipped.

These tests follow docs/CONTRACTS.md and the Team C must-do list:
five searches, pages from at least two sites, english words, all words,
title ranked above text, 10 results by default, ts_headline previews,
and every crawled site.

search() gives back {
    "pages": [...],
    "products": [...],
    "quotes": [...],
}
Each list holds at most limit results, best first. A list is empty when the
query does not fit that category."""
import os
import unittest

from dotenv import load_dotenv

import search

load_dotenv()

URL = os.environ.get("TEST_DATABASE_URL")

try:
    import psycopg
except ImportError:
    psycopg = None

PAGE_KEYS = {"url", "title", "score", "preview"}
PRODUCT_KEYS = {"url", "name", "price", "in_stock", "category", "score", "preview"}
QUOTE_KEYS = {"url", "text", "author", "tags", "score", "preview"}
RESULT_KEYS = {"pages", "products", "quotes"}
EMPTY_RESULTS = {"pages": [], "products": [], "quotes": []}

ATTIC = "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
SHARP = "https://books.toscrape.com/catalogue/sharp-objects_997/index.html"
POETRY = "https://books.toscrape.com/catalogue/category/books/poetry_23/index.html"
LIGHT_IN_TEXT = "https://books.toscrape.com/catalogue/notes-on-light_1/index.html"
MISSING = "https://books.toscrape.com/missing.html"
QUOTE = "https://quotes.toscrape.com/page/1/"
JOB = "https://realpython.github.io/fake-jobs/jobs/senior-python-developer-0.html"
LONG_PAGE = "https://books.toscrape.com/catalogue/long-page_2/index.html"
NEW_PAGE = "https://quotes.toscrape.com/tag/humor/page/1/"

# Five searches and the page expected first. The expected pages come from
# at least two sites. Run these after every ranking change.
FIVE_SEARCHES = [
    ("light attic", ATTIC),
    ("sharp objects", SHARP),
    ("einstein thinking", QUOTE),
    ("python developer", JOB),
    ("silverstein", ATTIC),
]

PAGES = [
    (ATTIC, 200, "A Light in the Attic",
     "It's hard to imagine a world without A Light in the Attic. "
     "This collection of poetry and drawings from Shel Silverstein."),
    (SHARP, 200, "Sharp Objects",
     "A reporter returns to her hometown to cover the murders of two girls."),
    (POETRY, 200, "Poetry", "Poetry books listed on this page."),
    (LIGHT_IN_TEXT, 200, "Unrelated Title",
     "This page mentions light only in the body text."),
    (QUOTE, 200, "Quotes to Scrape",
     "The world as we have created it is a process of our thinking. "
     "It cannot be changed without changing our thinking. Albert Einstein"),
    (JOB, 200, "Senior Python Developer",
     "A fake job posting for a senior python developer."),
    (LONG_PAGE, 200, "A Long Page",
     "padding " * 40 + "The rareword sits in the middle of a long page. " + "padding " * 40),
    (MISSING, 404, "Missing page",
     "light attic silverstein sharp objects einstein python"),
]


class FakeDB:
    """Answers search_pages with the rows given, or with None.
    Product and quote searches give back empty lists."""

    def __init__(self, rows=None):
        self.rows = rows
        self.calls = []

    def search_pages(self, query, limit):
        self.calls.append(("pages", query, limit))
        if self.rows is None:
            return None
        return self.rows[:limit]

    def search_products(self, query, limit):
        self.calls.append(("products", query, limit))
        return []

    def search_quotes(self, query, limit):
        self.calls.append(("quotes", query, limit))
        return []


def result(url, title, score, preview="preview"):
    return {"url": url, "title": title, "score": score, "preview": preview}


def site_of(url):
    return url.split("/")[2]


class TestSearchFakeDB(unittest.TestCase):
    def test_empty_query(self):
        db = FakeDB([result(ATTIC, "A Light in the Attic", 1.0)])
        self.assertEqual(search.search(db, ""), EMPTY_RESULTS)
        self.assertEqual(search.search(db, "   "), EMPTY_RESULTS)
        self.assertEqual(db.calls, [])

    def test_none_from_database_is_empty_list(self):
        found = search.search(FakeDB(None), "poetry", limit=5)
        self.assertEqual(found["pages"], [])
        self.assertEqual(found["products"], [])
        self.assertEqual(found["quotes"], [])

    def test_default_limit_is_10(self):
        rows = [result(f"https://example.com/{i}", f"Page {i}", 12 - i) for i in range(12)]
        found = search.search(FakeDB(rows), "page")
        self.assertLessEqual(len(found["pages"]), 10)
        self.assertLessEqual(len(found["products"]), 10)
        self.assertLessEqual(len(found["quotes"]), 10)

    def test_limit(self):
        rows = [result(ATTIC, "A Light in the Attic", 2.0),
                result(SHARP, "Sharp Objects", 1.0)]
        found = search.search(FakeDB(rows), "poetry", limit=1)
        self.assertLessEqual(len(found["pages"]), 1)
        self.assertLessEqual(len(found["products"]), 1)
        self.assertLessEqual(len(found["quotes"]), 1)

    def test_result_shape_and_order(self):
        rows = [result(ATTIC, "A Light in the Attic", 2.5, "a <b>light</b>"),
                result(SHARP, "Sharp Objects", 1.1)]
        found = search.search(FakeDB(rows), "light")
        self.assertIsInstance(found, dict)
        self.assertEqual(set(found), RESULT_KEYS)
        self.assertIsInstance(found["pages"], list)
        self.assertIsInstance(found["products"], list)
        self.assertIsInstance(found["quotes"], list)
        for item in found["pages"]:
            self.assertEqual(set(item), PAGE_KEYS)
            self.assertIsInstance(item["url"], str)
            self.assertIsInstance(item["title"], str)
            self.assertIsInstance(item["score"], (int, float))
            self.assertIsInstance(item["preview"], str)
        scores = [item["score"] for item in found["pages"]]
        self.assertEqual(scores, sorted(scores, reverse=True))


@unittest.skipUnless(URL, "set TEST_DATABASE_URL to a test Postgres database to run these")
@unittest.skipUnless(psycopg, 'pip install "psycopg[binary]" to run these')
class TestSearch(unittest.TestCase):
    def setUp(self):
        from general_database import GeneralDB
        self.db = GeneralDB(URL)
        for url, status, title, text in PAGES:
            self.db.save_page(url, status, title, text)
        self.db.commit()
        search.build_index(self.db)

    def tearDown(self):
        conn = getattr(self.db, "conn", None)
        if conn is not None:
            conn.close()

    def urls(self, rows):
        return [row["url"] for row in rows]

    def check_list(self, rows, keys, limit):
        self.assertIsInstance(rows, list)
        self.assertLessEqual(len(rows), limit)
        for item in rows:
            self.assertEqual(set(item), keys)
            self.assertIsInstance(item["url"], str)
            self.assertIsInstance(item["score"], (int, float))
            self.assertIsInstance(item["preview"], str)
        scores = [item["score"] for item in rows]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def check_results(self, found, limit=10):
        self.assertIsInstance(found, dict)
        self.assertEqual(set(found), RESULT_KEYS)
        self.check_list(found["pages"], PAGE_KEYS, limit)
        self.check_list(found["products"], PRODUCT_KEYS, limit)
        self.check_list(found["quotes"], QUOTE_KEYS, limit)
        for item in found["pages"]:
            self.assertIsInstance(item["title"], str)
        for item in found["products"]:
            self.assertIsInstance(item["name"], str)
            self.assertIsInstance(item["price"], (int, float))
            self.assertIsInstance(item["in_stock"], bool)
            self.assertIsInstance(item["category"], str)
        for item in found["quotes"]:
            self.assertIsInstance(item["text"], str)
            self.assertIsInstance(item["author"], str)
            self.assertIsInstance(item["tags"], list)

    def test_one_word(self):
        found = search.search(self.db, "silverstein")
        self.check_results(found)
        self.assertEqual(self.urls(found["pages"]), [ATTIC])

    def test_all_words(self):
        found = search.search(self.db, "light attic")
        self.check_results(found)
        self.assertEqual(self.urls(found["pages"]), [ATTIC])
        self.assertNotIn(LIGHT_IN_TEXT, self.urls(found["pages"]))

    def test_word_forms(self):
        found = search.search(self.db, "book")
        self.check_results(found)
        self.assertIn(POETRY, self.urls(found["pages"]))

    def test_common_words_are_dropped(self):
        found = search.search(self.db, "the attic")
        self.check_results(found)
        self.assertEqual(self.urls(found["pages"]), [ATTIC])

    def test_unknown_word(self):
        self.assertEqual(search.search(self.db, "xyzzy"), EMPTY_RESULTS)

    def test_limit(self):
        found = search.search(self.db, "light", limit=1)
        self.check_results(found, limit=1)

    def test_default_limit(self):
        for i in range(12):
            self.db.save_page(f"https://books.toscrape.com/catalogue/extra-{i}/index.html",
                              200, f"Extra {i}", "sharedword appears here")
        self.db.commit()
        search.build_index(self.db)
        found = search.search(self.db, "sharedword")
        self.check_results(found)
        self.assertEqual(len(found["pages"]), 10)

    def test_broken_pages_left_out(self):
        found = search.search(self.db, "silverstein")
        self.assertNotIn(MISSING, self.urls(found["pages"]))

    def test_title_ranks_above_text(self):
        found = search.search(self.db, "light")
        self.check_results(found)
        self.assertGreaterEqual(len(found["pages"]), 2)
        self.assertEqual(found["pages"][0]["url"], ATTIC)
        self.assertIn(LIGHT_IN_TEXT, self.urls(found["pages"]))

    def test_preview_around_the_match(self):
        found = search.search(self.db, "rareword")
        self.check_results(found)
        self.assertEqual(len(found["pages"]), 1)
        preview = found["pages"][0]["preview"]
        full_text = [text for url, status, title, text in PAGES if url == LONG_PAGE][0]
        self.assertIn("<b>", preview)
        self.assertIn("</b>", preview)
        self.assertLess(len(preview), len(full_text))

    def test_pages_from_every_site(self):
        book = search.search(self.db, "silverstein")
        quote = search.search(self.db, "einstein")
        job = search.search(self.db, "developer")
        self.check_results(book)
        self.check_results(quote)
        self.check_results(job)
        self.assertEqual(book["pages"][0]["url"], ATTIC)
        self.assertEqual(quote["pages"][0]["url"], QUOTE)
        self.assertEqual(job["pages"][0]["url"], JOB)

    def test_one_search_can_find_pages_from_two_sites(self):
        found = search.search(self.db, "world")
        self.check_results(found)
        sites = {site_of(url) for url in self.urls(found["pages"])}
        self.assertIn(ATTIC, self.urls(found["pages"]))
        self.assertIn(QUOTE, self.urls(found["pages"]))
        self.assertGreaterEqual(len(sites), 2)

    def test_five_searches_use_pages_from_at_least_two_sites(self):
        expected_sites = {site_of(url) for query, url in FIVE_SEARCHES}
        self.assertEqual(len(FIVE_SEARCHES), 5)
        self.assertGreaterEqual(len(expected_sites), 2)

        for query, expected_first in FIVE_SEARCHES:
            with self.subTest(query=query):
                found = search.search(self.db, query)
                self.check_results(found)
                self.assertGreaterEqual(len(found["pages"]), 1, query)
                self.assertEqual(found["pages"][0]["url"], expected_first, query)

    def test_new_page_can_be_searched(self):
        self.db.save_page(NEW_PAGE, 200, "Humor Quotes",
                          "A later crawl saved this page about xylophone humor.")
        self.db.commit()
        search.build_index(self.db)
        old = search.search(self.db, "silverstein")
        new = search.search(self.db, "xylophone")
        self.assertEqual(old["pages"][0]["url"], ATTIC)
        self.assertEqual(new["pages"][0]["url"], NEW_PAGE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
