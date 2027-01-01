"""Tests for the website (app.py). Run from the repo folder:

    python -m unittest tests.test_app -v

No database and no internet: open_db, search and find_products are swapped for fakes.
"""
import math
import os
import tempfile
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
        text = answer.get_data(as_text=True)
        answer.close()
        return text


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


class TestCrawlScreen(WebsiteTest):
    """The crawl runs right away instead of on a thread, so the tests do not have to wait."""

    def setUp(self):
        super().setUp()
        folder, old = tempfile.TemporaryDirectory(), os.getcwd()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, old)
        os.chdir(folder.name)   # crawl_log.jsonl lands here, not in the project
        self.crawl = self.swap("crawl", side_effect=self.fake_crawl)
        self.build_index = self.swap("build_index")
        self.thread = self.swap("threading").Thread
        self.thread.side_effect = lambda target, args, daemon: mock.Mock(start=lambda: target(*args))
        website.crawl_state.update(running=False, limit=0, counts=None, problem=None)
        self.usual_limit = website.CrawlSettings().max_pages

    def fake_crawl(self, db, counts):
        self.limit_used = website.CrawlSettings().max_pages
        website.crawl_log.log_external("http://b.com", "http://a.com")
        return {"pages": 3, "external": 1, "broken": 0}

    def start(self, limit):
        return self.browser.post("/crawl", data={"limit": limit}, follow_redirects=True).get_data(as_text=True)

    def progress(self):
        return self.browser.get("/crawl/log").get_json()

    def test_opening_the_screen_does_not_start_a_crawl(self):
        self.assertIn("Start crawl", self.page("/crawl"))
        self.crawl.assert_not_called()

    def test_starts_a_crawl_with_the_limit(self):
        self.start("7")
        self.assertEqual(self.limit_used, 7)
        self.assertEqual(website.CrawlSettings().max_pages, self.usual_limit, "the usual limit is put back")

    def test_finished_crawl_can_be_searched_and_closes_the_database(self):
        self.start("7")
        self.build_index.assert_called_once_with(self.db)
        self.db.conn.close.assert_called_once()
        now = self.progress()
        self.assertEqual((now["running"], now["problem"], now["counts"]["pages"]), (False, None, 3))

    def test_bad_limits_do_not_start_a_crawl(self):
        for limit in ("0", "-5", "abc", "", "2.5", str(website.MOST_PAGES + 1)):
            self.assertIn('role="alert"', self.start(limit), limit)
        self.crawl.assert_not_called()

    def test_only_one_crawl_at_a_time(self):
        website.crawl_state["running"] = True
        self.assertIn("already running", self.start("5"))
        self.crawl.assert_not_called()

    def test_a_crash_is_reported_and_another_crawl_can_start(self):
        self.crawl.side_effect = RuntimeError("secret details")
        with self.assertLogs(website.app.logger):
            self.start("5")
        now = self.progress()
        self.assertFalse(now["running"])
        self.assertIn("stopped because of an error", now["problem"])
        self.assertNotIn("secret details", now["problem"])
        self.assertEqual(website.CrawlSettings().max_pages, self.usual_limit)
        self.db.conn.close.assert_called_once()

    def test_log_leaves_out_a_line_that_is_still_being_written(self):
        with open(website.crawl_log.LOG_FILE, "w", encoding="utf-8") as f:
            f.write('{"event": "start"}\n{"event": "pa')
        self.assertEqual(self.progress()["lines"], [{"event": "start"}])

    def test_no_log_yet(self):
        self.assertEqual(self.progress()["lines"], [])

    def test_graph_page_is_served(self):
        self.assertIn("showLive", self.page("/crawl/graph?live"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
