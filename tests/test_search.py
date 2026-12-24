"""Team C tests. Run from the repo folder:  python -m unittest tests/test_search.py -v

The search() tests with a fake database need no Postgres.
The search() tests with GeneralDB need TEST_DATABASE_URL. Use a separate, empty
test database: GeneralDB drops its tables when it opens, so any data in it is lost.

    PowerShell:  $env:TEST_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/books_test"
    Mac/Linux:   export TEST_DATABASE_URL="postgresql://postgres:postgres@localhost:5432/books_test"

Without TEST_DATABASE_URL the GeneralDB tests are skipped."""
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

RESULT_KEYS = {"url", "title", "score", "preview"}

ATTIC = "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
SHARP = "https://books.toscrape.com/catalogue/sharp-objects_997/index.html"
POETRY = "https://books.toscrape.com/catalogue/category/books/poetry_23/index.html"
LIGHT_IN_TEXT = "https://books.toscrape.com/catalogue/notes-on-light_1/index.html"
MISSING = "https://books.toscrape.com/missing.html"
QUOTE = "https://quotes.toscrape.com/page/1/"
JOB = "https://realpython.github.io/fake-jobs/jobs/senior-python-developer-0.html"
LONG_PAGE = "https://books.toscrape.com/catalogue/long-page_2/index.html"

# Five searches and the page expected first. Run these after every ranking change.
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
    """Answers search_pages with the rows given, or with None."""

    def __init__(self, rows=None):
        self.rows = rows
        self.calls = []

    def search_pages(self, query, limit):
        self.calls.append((query, limit))
        if self.rows is None:
            return None
        return self.rows[:limit]


def result(url, title, score, preview="preview"):
    return {"url": url, "title": title, "score": score, "preview": preview}


def build_search_vector(db):
    """search() needs search_vector. These tests add it until build_index() does."""
    db.conn.execute("ALTER TABLE pages ADD COLUMN IF NOT EXISTS search_vector tsvector")
    db.conn.execute(
        "UPDATE pages SET search_vector = "
        "setweight(to_tsvector('english', coalesce(title, '')), 'A') || "
        "setweight(to_tsvector('english', coalesce(text, '')), 'B')")
    db.commit()


class TestSearchFakeDB(unittest.TestCase):
    def test_empty_query(self):
        db = FakeDB([result(ATTIC, "A Light in the Attic", 1.0)])
        self.assertEqual(search.search(db, ""), [])
        self.assertEqual(search.search(db, "   "), [])
        self.assertEqual(db.calls, [])

    def test_none_from_database_is_empty_list(self):
        self.assertEqual(search.search(FakeDB(None), "poetry", limit=5), [])

    def test_asks_database_for_query_and_limit(self):
        rows = [result(ATTIC, "A Light in the Attic", 2.0),
                result(SHARP, "Sharp Objects", 1.0)]
        db = FakeDB(rows)
        found = search.search(db, "poetry", limit=1)
        self.assertEqual(db.calls, [("poetry", 1)])
        self.assertEqual(found, rows[:1])

    def test_default_limit_is_10(self):
        rows = [result(f"https://example.com/{i}", f"Page {i}", 12 - i) for i in range(12)]
        db = FakeDB(rows)
        found = search.search(db, "page")
        self.assertEqual(db.calls, [("page", 10)])
        self.assertEqual(len(found), 10)

    def test_result_shape_and_order(self):
        rows = [result(ATTIC, "A Light in the Attic", 2.5, "a <b>light</b>"),
                result(SHARP, "Sharp Objects", 1.1)]
        found = search.search(FakeDB(rows), "light")
        self.assertIsInstance(found, list)
        for item in found:
            self.assertEqual(set(item), RESULT_KEYS)
            self.assertIsInstance(item["url"], str)
            self.assertIsInstance(item["title"], str)
            self.assertIsInstance(item["score"], (int, float))
            self.assertIsInstance(item["preview"], str)
        scores = [item["score"] for item in found]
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
        build_search_vector(self.db)

    def tearDown(self):
        conn = getattr(self.db, "conn", None)
        if conn is not None:
            conn.close()

    def urls(self, rows):
        return [row["url"] for row in rows]

    def test_one_word(self):
        found = search.search(self.db, "silverstein")
        self.assertEqual(self.urls(found), [ATTIC])

    def test_all_words(self):
        found = search.search(self.db, "light attic")
        self.assertEqual(self.urls(found), [ATTIC])
        self.assertNotIn(LIGHT_IN_TEXT, self.urls(found))

    def test_word_forms(self):
        found = search.search(self.db, "book")
        self.assertIn(POETRY, self.urls(found))

    def test_common_words_are_dropped(self):
        found = search.search(self.db, "the attic")
        self.assertEqual(self.urls(found), [ATTIC])

    def test_unknown_word(self):
        self.assertEqual(search.search(self.db, "xyzzy"), [])

    def test_limit(self):
        found = search.search(self.db, "light", limit=1)
        self.assertEqual(len(found), 1)

    def test_default_limit(self):
        for i in range(12):
            self.db.save_page(f"https://books.toscrape.com/catalogue/extra-{i}/index.html",
                              200, f"Extra {i}", "sharedword appears here")
        self.db.commit()
        build_search_vector(self.db)
        found = search.search(self.db, "sharedword")
        self.assertEqual(len(found), 10)

    def test_broken_pages_left_out(self):
        found = search.search(self.db, "silverstein")
        self.assertNotIn(MISSING, self.urls(found))

    def test_best_first(self):
        found = search.search(self.db, "light")
        scores = [row["score"] for row in found]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_title_ranks_above_text(self):
        found = search.search(self.db, "light")
        self.assertGreaterEqual(len(found), 2)
        self.assertEqual(found[0]["url"], ATTIC)
        self.assertIn(LIGHT_IN_TEXT, self.urls(found))

    def test_preview_around_the_match(self):
        found = search.search(self.db, "rareword")
        self.assertEqual(len(found), 1)
        preview = found[0]["preview"]
        full_text = [text for url, status, title, text in PAGES if url == LONG_PAGE][0]
        self.assertIn("<b>", preview)
        self.assertIn("</b>", preview)
        self.assertLess(len(preview), len(full_text))

    def test_pages_from_every_site(self):
        self.assertEqual(search.search(self.db, "silverstein")[0]["url"], ATTIC)
        self.assertEqual(search.search(self.db, "einstein")[0]["url"], QUOTE)
        self.assertEqual(search.search(self.db, "developer")[0]["url"], JOB)

    def test_five_searches(self):
        sites = set()
        for query, expected_first in FIVE_SEARCHES:
            with self.subTest(query=query):
                found = search.search(self.db, query)
                self.assertGreaterEqual(len(found), 1, query)
                self.assertEqual(found[0]["url"], expected_first, query)
                sites.add(expected_first.split("/")[2])
        self.assertGreaterEqual(len(sites), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
