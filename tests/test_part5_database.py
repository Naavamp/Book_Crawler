"""Part 5 tests (PostgreSQL). Run from the repo folder:

    python -m unittest tests/test_part5_database.py -v

They need a Postgres database to use, given in the TEST_DATABASE_URL environment variable.
Use a separate test database. Each test creates its own isolated schema.

    pip install "psycopg[binary]"
    PowerShell:  $env:TEST_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/books_test"
    Mac/Linux:   export TEST_DATABASE_URL="postgresql://postgres:postgres@localhost:5432/books_test"

Without TEST_DATABASE_URL every test here is skipped."""

import os
import unittest
import uuid
from dotenv import load_dotenv

load_dotenv()

URL = os.environ.get("TEST_DATABASE_URL")

try:
    import psycopg
    from psycopg import sql
    from psycopg.conninfo import make_conninfo
except ImportError:
    psycopg = None


def make_book(upc, category="Poetry", price=51.77):
    return {
        "url": f"https://books.toscrape.com/catalogue/{upc}/index.html",
        "upc": upc,
        "title": f"Book {upc}",
        "price": price,
        "rating": 3,
        "in_stock": True,
        "category": category
    }


@unittest.skipUnless(URL, "set TEST_DATABASE_URL to a test Postgres database to run these")
@unittest.skipUnless(psycopg, 'pip install "psycopg[binary]" to run these')
class TestBookDB(unittest.TestCase):

    def setUp(self):
        from book_database import BookDB
        self.BookDB = BookDB

        # Each test gets its own isolated schema.
        self.schema = "test_" + uuid.uuid4().hex

        with psycopg.connect(URL, autocommit=True) as conn:
            conn.execute(
                sql.SQL("CREATE SCHEMA {}").format(
                    sql.Identifier(self.schema)
                )
            )

        self.addCleanup(self.remove_schema)

        self.address = make_conninfo(
            URL, options=f"-c search_path={self.schema}"
        )

        self.db = BookDB(self.address)
        self.addCleanup(self.db.conn.close)

    def remove_schema(self):
        with psycopg.connect(URL, autocommit=True) as conn:
            conn.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(
                    sql.Identifier(self.schema)
                )
            )

    def test_starts_empty(self):
        for table in ("categories", "books", "pages", "links"):
            self.assertEqual(self.db.count(table), 0, table)

    def test_unknown_table(self):
        with self.assertRaises(ValueError):
            self.db.count("students")

    def test_two_books_one_category(self):
        self.db.save_book(make_book("a1"))
        self.db.save_book(make_book("a2"))
        self.assertEqual(self.db.count("books"), 2)
        self.assertEqual(self.db.count("categories"), 1)

    def test_two_categories(self):
        self.db.save_book(make_book("a1", "Poetry"))
        self.db.save_book(make_book("a2", "Travel"))
        self.assertEqual(self.db.count("categories"), 2)

    def test_same_book_twice_is_one_row(self):
        self.db.save_book(make_book("a1"))
        self.db.save_book(make_book("a1"))
        self.assertEqual(self.db.count("books"), 1)

    def test_pages_and_links(self):
        self.db.save_page(
            "https://books.toscrape.com/index.html", 200
        )
        self.db.save_page(
            "https://books.toscrape.com/missing.html", 404
        )
        self.db.save_link(
            "https://books.toscrape.com/index.html",
            "https://books.toscrape.com/missing.html"
        )

        self.assertEqual(self.db.count("pages"), 2)
        self.assertEqual(self.db.count("links"), 1)

    def test_values_are_saved_after_commit(self):
        self.db.save_book(make_book("a1", "Poetry", 51.77))
        self.db.commit()

        with psycopg.connect(self.address) as conn:
            row = conn.execute(
                "SELECT b.title, b.price, b.rating, b.in_stock, c.name "
                "FROM books b JOIN categories c ON b.category_id = c.id"
            ).fetchone()

        self.assertIsNotNone(row, "nothing in books after commit()")

        title, price, rating, in_stock, category = row

        self.assertEqual(title, "Book a1")
        self.assertAlmostEqual(float(price), 51.77, places=2)
        self.assertEqual(rating, 3)
        self.assertTrue(in_stock)
        self.assertEqual(category, "Poetry")

    def test_opening_again_preserves_data(self):
        self.db.save_book(make_book("a1"))
        self.db.save_page("https://example.com/page", 200)
        self.db.save_link(
            "https://example.com/page",
            "https://example.com/other"
        )
        self.db.commit()

        second = self.BookDB(self.address)

        try:
            for table in ("categories", "books", "pages", "links"):
                self.assertEqual(second.count(table), 1, table)
        finally:
            second.conn.close()

    def test_same_url_updates_existing_page(self):
        url = "https://example.com/page"

        self.db.save_page(url, 200, "Old title", "Old text")
        self.db.save_page(url, 200, "New title", "New text")
        self.db.commit()

        self.assertEqual(self.db.count("pages"), 1)

        row = self.db.conn.execute(
            "SELECT title, text FROM pages WHERE url = %s",
            (url,)
        ).fetchone()

        self.assertEqual(row, ("New title", "New text"))

    def test_every_link_occurrence_is_saved(self):
        source = "https://example.com/page"
        target = "https://example.com/other"

        self.db.save_link(source, target)
        self.db.save_link(source, target)
        self.db.commit()

        self.assertEqual(self.db.count("links"), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
