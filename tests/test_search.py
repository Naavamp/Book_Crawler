"""The test searches for Team C: what someone types, and what should come back.

Needs a Postgres database named by TEST_DATABASE_URL, and is skipped without one.
The pages table in that database is deleted, and GeneralDB drops other tables,
so it must never be the real database.

Run:  python -m unittest tests/test_search.py -v
"""
import os
import unittest

import psycopg

import settings  # noqa: F401  (loads .env)
from general_database import GeneralDB
from search import build_index, search

TEST_URL = os.getenv("TEST_DATABASE_URL")

SITE = "https://books.toscrape.com/"
SUFFIX = " | Books to Scrape - Sandbox"

LIGHT = "A Light in the Attic"
SHARP = "Sharp Objects"
SAPIENS = "Sapiens: A Brief History of Humankind"
BOAT = ("The Boys in the Boat: Nine Americans and Their Epic Quest "
        "for Gold at the 1936 Berlin Olympics")
HIMALAYAS = "It's Only the Himalayas"
SONNETS = "Shakespeare's Sonnets"
FREE = "Set Me Free"
POETRY = "Poetry"
BOOKS = [
    LIGHT, SHARP, SAPIENS, BOAT, HIMALAYAS, SONNETS, FREE,
    "Quarter Life Poetry: Poems for the Young, Broke and Hangry",
    "Leave This Song Behind: Teen Poetry at Its Best",
]


def sample_pages():
    """A small copy of the site: (url, title, text) for each page."""
    pages = [
        (f"{SITE}book-{number}.html", title, f"{title}. In stock. Product description.")
        for number, title in enumerate(BOOKS)
    ]
    pages.append((f"{SITE}poetry.html", POETRY, "Poetry. " + " ".join(BOOKS[-2:])))
    # A list page that names every book, so a title match has something to beat.
    pages.append((f"{SITE}index.html", "All products", "All products. " + " ".join(BOOKS)))
    return pages


@unittest.skipUnless(TEST_URL, "set TEST_DATABASE_URL to run the search tests")
class TestSearches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if TEST_URL == os.getenv("DATABASE_URL"):
            raise RuntimeError("TEST_DATABASE_URL must not be the real database")
        with psycopg.connect(TEST_URL) as conn:
            conn.execute("DROP TABLE IF EXISTS pages")
        cls.db = GeneralDB(TEST_URL)
        for url, title, text in sample_pages():
            cls.db.save_page(url, 200, title + SUFFIX, text)
        cls.db.commit()
        build_index(cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.db.conn.close()

    def titles(self, query):
        """The titles of the results, best first, without the site name."""
        return [result["title"].removesuffix(SUFFIX) for result in search(self.db, query)]

    def assert_first(self, query, title):
        self.assertEqual(self.titles(query)[:1], [title], f"searched for {query!r}")

    def test_01_exact_title_words(self):
        self.assert_first("light attic", LIGHT)

    def test_02_plural_and_word_order(self):
        self.assert_first("attics light", LIGHT)

    def test_03_title_beats_list_page(self):
        self.assert_first("sharp objects", SHARP)

    def test_04_capital_letters(self):
        self.assert_first("SAPIENS", SAPIENS)

    def test_05_words_apart_in_title(self):
        self.assert_first("boys boat", BOAT)

    def test_06_single_word(self):
        self.assert_first("himalayas", HIMALAYAS)

    def test_07_apostrophe(self):
        self.assert_first("shakespeare sonnets", SONNETS)

    def test_08_very_common_word(self):
        self.assert_first("set me free", FREE)

    def test_09_broad_word(self):
        self.assertIn(POETRY, self.titles("poetry")[:3])

    def test_10_word_that_is_not_there(self):
        self.assertEqual(self.titles("zzzzz"), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
