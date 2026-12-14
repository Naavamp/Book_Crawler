"""Part 3 tests. Run from the repo folder:  python -m unittest tests/test_part3_parsers.py -v

The pages are saved copies in tests/pages, so no network is needed."""
import unittest
from pathlib import Path

from parsers import find_links, read_book

PAGES = Path(__file__).parent / "pages"
SITE = "https://books.toscrape.com/"
BOOK_URL = SITE + "catalogue/a-light-in-the-attic_1000/index.html"


def page(name):
    return (PAGES / name).read_text(encoding="utf-8")


class TestFindLinks(unittest.TestCase):
    def setUp(self):
        self.links = find_links(page("index.html"), SITE + "index.html")
        self.assertIsInstance(self.links, list, "find_links should give back a list")

    def test_relative_links_become_full_urls(self):
        self.assertIn(SITE + "catalogue/page-2.html", self.links)
        self.assertIn(SITE + "catalogue/category/books/poetry_23/index.html", self.links)

    def test_no_hash_part(self):
        for link in self.links:
            self.assertNotIn("#", link)

    def test_each_link_once(self):
        self.assertEqual(len(self.links), len(set(self.links)))
        self.assertEqual(self.links.count(BOOK_URL), 1)

    def test_no_mailto(self):
        self.assertFalse(any(link.startswith("mailto:") for link in self.links))

    def test_keeps_links_to_other_sites(self):
        self.assertIn("https://www.example.com/about", self.links)

    def test_exact_list(self):
        self.assertEqual(self.links, [
            SITE + "index.html",
            SITE + "catalogue/category/books/poetry_23/index.html",
            SITE + "catalogue/category/books/travel_2/index.html",
            BOOK_URL,
            SITE + "catalogue/page-2.html",
            "https://www.example.com/about",
        ])

    def test_links_on_a_book_page_use_its_folder(self):
        links = find_links(page("book.html"), BOOK_URL)
        self.assertIn(SITE + "index.html", links)
        self.assertIn(SITE + "catalogue/category/books/poetry_23/index.html", links)
        # "#top" with the #part taken off is the page's own url, so it is in the list once
        self.assertEqual(links.count(BOOK_URL), 1)


class TestReadBook(unittest.TestCase):
    def setUp(self):
        self.book = read_book(page("book.html"), BOOK_URL)
        self.assertIsInstance(self.book, dict, "read_book should give back a dict on a book page")

    def test_not_a_book_page(self):
        self.assertIsNone(read_book(page("index.html"), SITE + "index.html"))

    def test_keys(self):
        self.assertEqual(set(self.book), {"url", "upc", "title", "price", "rating", "in_stock", "category"})

    def test_url_title_upc(self):
        self.assertEqual(self.book["url"], BOOK_URL)
        self.assertEqual(self.book["title"], "A Light in the Attic")
        self.assertEqual(self.book["upc"], "a897fe39b1053632")

    def test_price_is_a_float(self):
        self.assertEqual(self.book["price"], 51.77)
        self.assertIsInstance(self.book["price"], float)

    def test_rating_is_a_number(self):
        self.assertEqual(self.book["rating"], 3)
        self.assertIsInstance(self.book["rating"], int)

    def test_in_stock_is_true_or_false(self):
        self.assertIs(self.book["in_stock"], True)

    def test_category(self):
        self.assertEqual(self.book["category"], "Poetry")


if __name__ == "__main__":
    unittest.main(verbosity=2)
