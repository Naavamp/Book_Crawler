"""Tests for the website (app.py). Run from the repo folder:

    python -m unittest tests.test_app -v

No database and no internet: open_db, search and find_products are swapped for fakes.
"""
import math
import unittest
from unittest import mock

import app as website

PAGE = {"url": "http://a.com/1", "title": "First page", "score": 2.0, "preview": "a <b>light</b> in it"}
PAGE2 = {"url": "http://a.com/2", "title": "Second page", "score": 1.0, "preview": "more"}
PRODUCT = {"url": "http://a.com/p", "name": "Lamp", "price": 5.5, "in_stock": True, "category": "Home"}
QUOTE = {"url": "http://a.com/q", "text": "Be yourself.", "author": "Someone", "tags": ["life"]}


class FakeDB:
    """Stands in for GeneralDB. Remembers whether its connection was closed."""
    def __init__(self):
        self.conn = mock.Mock()


class WebsiteTest(unittest.TestCase):
    def setUp(self):
        self.db = FakeDB()
        self.open_db = self.swap("open_db", return_value=self.db)
        self.search = self.swap("search", return_value=[])
        self.find_products = self.swap("find_products", return_value=[])
        self.browser = website.app.test_client()

    def swap(self, name, **kwargs):
        patch = mock.patch.object(website, name, **kwargs)
        self.addCleanup(patch.stop)
        return patch.start()

    def page(self, url, status=200):
        answer = self.browser.get(url)
        self.assertEqual(answer.status_code, status)
        return answer.get_data(as_text=True)


class TestSearchScreen(WebsiteTest):
    def test_opens_without_searching(self):
        self.assertIn("<h1>Search</h1>", self.page("/"))
        self.search.assert_not_called()
        self.open_db.assert_not_called()

    def test_passes_the_words_to_search(self):
        self.page("/?q=light+attic")
        self.search.assert_called_once_with(self.db, "light attic")

    def test_shows_title_link_and_preview_in_order(self):
        self.search.return_value = [PAGE, PAGE2]
        html = self.page("/?q=light")
        self.assertIn('<a href="http://a.com/1">First page</a>', html)
        self.assertIn("a <b>light</b> in it", html)
        self.assertLess(html.index("First page"), html.index("Second page"))

    def test_shows_the_three_sections_from_issue_77(self):
        self.search.return_value = {"pages": [PAGE], "products": [PRODUCT], "quotes": [QUOTE]}
        html = self.page("/?q=light")
        for words in ("First page", "Lamp", "5.50", "Be yourself.", "Someone"):
            self.assertIn(words, html)

    def test_nothing_found(self):
        for nothing in ([], {"pages": [], "products": [], "quotes": []}):
            self.search.return_value = nothing
            self.assertIn("Nothing found", self.page("/?q=zzz"))

    def test_html_from_other_websites_is_not_run(self):
        bad = "<script>alert(1)</script>"
        self.search.return_value = [dict(PAGE, title=bad, preview=bad)]
        self.assertNotIn("<script>", self.page("/?q=" + bad))


class TestProductsScreen(WebsiteTest):
    def test_opens_without_a_range(self):
        self.assertIn("Products by price", self.page("/products"))
        self.find_products.assert_not_called()

    def test_passes_the_range_to_find_products(self):
        self.page("/products?low=5&high=9.99")
        self.find_products.assert_called_once_with(self.db, 5.0, 9.99)

    def test_an_empty_box_means_no_limit(self):
        self.page("/products?low=5&high=")
        self.find_products.assert_called_once_with(self.db, 5.0, math.inf)

    def test_shows_products(self):
        self.find_products.return_value = [PRODUCT, dict(PRODUCT, name="Vase", in_stock=False)]
        html = self.page("/products?low=1")
        for words in ("2 products", "Lamp", "5.50", "In stock", "Vase", "Out of stock"):
            self.assertIn(words, html)

    def test_bad_prices_show_a_message(self):
        for query in ("low=abc", "low=-5", "high=nan", "low=10&high=5"):
            self.assertIn('role="alert"', self.page("/products?" + query), query)
        self.find_products.assert_not_called()


class TestDatabase(WebsiteTest):
    def test_connection_is_closed_after_the_page(self):
        self.page("/?q=light")
        self.db.conn.close.assert_called_once()

    def test_connection_is_closed_after_a_crash_too(self):
        self.search.side_effect = RuntimeError("secret details")
        with self.assertLogs(website.app.logger):
            html = self.page("/?q=light", status=500)
        self.assertIn("Something went wrong", html)
        self.assertNotIn("secret details", html)
        self.db.conn.close.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)