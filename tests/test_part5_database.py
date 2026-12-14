"""Part 5 tests. Run from the repo folder:  python -m unittest tests/test_part5_database.py -v

Each test uses its own database file in a temporary folder, so books.db is not touched."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from database import BookDB


def make_book(upc, category="Poetry", price=51.77):
    return {"url": f"https://books.toscrape.com/catalogue/{upc}/index.html", "upc": upc,
            "title": f"Book {upc}", "price": price, "rating": 3, "in_stock": True, "category": category}


class TestBookDB(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = str(Path(self.folder.name) / "test.db")
        self.db = BookDB(self.path)

    def tearDown(self):
        conn = getattr(self.db, "conn", None)
        if conn is not None:
            conn.close()
        self.folder.cleanup()

    def test_starts_empty(self):
        for table in ("categories", "books", "pages", "links"):
            self.assertEqual(self.db.count(table), 0, table)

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
        self.db.save_page("https://books.toscrape.com/index.html", 200)
        self.db.save_page("https://books.toscrape.com/missing.html", 404)
        self.db.save_link("https://books.toscrape.com/index.html", "https://books.toscrape.com/missing.html")
        self.assertEqual(self.db.count("pages"), 2)
        self.assertEqual(self.db.count("links"), 1)

    def test_values_are_saved_in_the_file(self):
        self.db.save_book(make_book("a1", "Poetry", 51.77))
        self.db.commit()
        conn = sqlite3.connect(self.path)
        try:
            row = conn.execute("SELECT b.title, b.price, b.rating, b.in_stock, c.name "
                               "FROM books b JOIN categories c ON b.category_id = c.id").fetchone()
        finally:
            conn.close()
        self.assertEqual(row, ("Book a1", 51.77, 3, 1, "Poetry"))

    def test_opening_again_starts_empty(self):
        self.db.save_book(make_book("a1"))
        self.db.commit()
        second = BookDB(self.path)
        self.assertEqual(second.count("books"), 0, "drop the old tables when the database is opened")
        if getattr(second, "conn", None) is not None:
            second.conn.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
