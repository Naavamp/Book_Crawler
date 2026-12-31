"""Contract test. Run from the repo folder:  python -m unittest tests/test_contract.py -v

Checks names, arguments and shapes only: that every function and GeneralDB method in
docs/CONTRACTS.md exists, takes the agreed arguments (extra optional arguments after
them are allowed), and gives back the agreed shape. It does NOT check that the answers
are right; each team's own tests do that. It passes on the stubs, and it must keep
passing as each team replaces its stubs with real code.

Functions that need the database get a fake one, so this test needs no database."""
import inspect
import unittest

import crawler
import general_database
import link_map
import products
import search

PRODUCT_KEYS = {"url": str, "name": str, "price": (int, float), "in_stock": bool, "category": str}
PAGE_RESULT_KEYS = {"url": str, "title": str, "score": (int, float), "preview": str}
PRODUCT_RESULT_KEYS = {"url": str, "name": str, "price": (int, float), "in_stock": bool,
                       "category": str, "score": (int, float), "preview": str}
QUOTE_RESULT_KEYS = {"url": str, "text": str, "author": str, "tags": list,
                     "score": (int, float), "preview": str}
SEARCH_KEYS = {"pages", "products", "quotes"}
PRODUCT_PAGE = "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
QUOTE_PAGE = "https://quotes.toscrape.com/page/1/"
KINDS = ("product", "text", "job", "quote", "article")
KIND_KEYS = {
    "text": {"title": str, "text": str},
    "job": {"url": str, "title": str, "company": str, "location": str, "date_posted": str},
    "quote": {"url": str, "text": str, "author": str, "tags": list},
    "article": {"url": str, "headline": str, "author": str, "date_published": str},
}
OTHER_PAGE = "https://books.toscrape.com/catalogue/category/books/poetry_23/index.html"


class FakeDB:
    """Answers any method with an empty result, so functions can be called.
    Search methods give back [], the same as the real database."""
    def search_pages(self, query, limit):
        return []

    def search_products(self, query, limit):
        return []

    def search_quotes(self, query, limit):
        return []

    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def arguments(function):
    return list(inspect.signature(function).parameters.values())


def check_arguments(test, function, names):
    """The agreed names come first, in order; anything after them must be optional."""
    params = arguments(function)
    test.assertEqual([p.name for p in params[:len(names)]], names)
    for extra in params[len(names):]:
        test.assertIsNot(extra.default, inspect.Parameter.empty,
                         f"extra argument {extra.name!r} must have a default")


class TestArguments(unittest.TestCase):
    def test_each_function_takes_the_agreed_arguments(self):
        agreed = {
            crawler.crawl: ["db", "counts"],
            link_map.top_linked: ["db", "n"],
            products.make_extractor: ["html", "url"],
            products.read_product: ["html", "url"],
            products.find_products: ["db", "low", "high"],
            search.build_index: ["db"],
            search.search: ["db", "query", "limit"],
        }
        for function, names in agreed.items():
            with self.subTest(function=function.__name__):
                check_arguments(self, function, names)

    def test_search_limit_defaults_to_10(self):
        self.assertEqual(inspect.signature(search.search).parameters["limit"].default, 10)


DB_METHODS = {
    "__init__": ["self", "address"],
    "save_page": ["self", "url", "status", "title", "text"],
    "save_title": ["self", "title"],
    "save_text": ["self", "text"],
    "save_link": ["self", "from_url", "to_url"],
    "save_product": ["self", "product"],
    "commit": ["self"],
    "get_products" : ["self"]
}


class TestDatabase(unittest.TestCase):
    # GeneralDB is not built yet (see docs/CONTRACTS.md), so this check is expected to
    # fail. Team A: remove this decorator once GeneralDB has every method below.
    @unittest.expectedFailure
    def test_generaldb_has_every_contract_method(self):
        db_class = general_database.GeneralDB
        for name, names in DB_METHODS.items():
            with self.subTest(method=name):
                method = db_class.__dict__.get(name)
                self.assertIsNotNone(method, f"GeneralDB.{name} is missing")
                check_arguments(self, method, names)


class TestShapes(unittest.TestCase):
    def check_keys(self, item, keys):
        self.assertEqual(set(item), set(keys))
        for key, kind in keys.items():
            self.assertIsInstance(item[key], kind, key)

    def test_top_linked(self):
        result = link_map.top_linked(FakeDB(), 2)
        self.assertIsInstance(result, list)
        self.assertLessEqual(len(result), 2)
        for url, count in result:
            self.assertIsInstance(url, str)
            self.assertIsInstance(count, int)

    def test_make_extractor(self):
        for url in (PRODUCT_PAGE, QUOTE_PAGE, OTHER_PAGE):
            extractor = products.make_extractor("<html></html>", url)
            self.assertIn(extractor.kind, KINDS)
            self.assertTrue(callable(extractor.extract))
            if extractor.kind in KIND_KEYS:
                self.check_keys(extractor.extract(), KIND_KEYS[extractor.kind])

    def test_read_product(self):
        result = products.read_product("<html></html>", PRODUCT_PAGE)
        if result is not None:
            self.check_keys(result, PRODUCT_KEYS)

    def test_find_products_cheapest_first(self):
        result = products.find_products(FakeDB(), 0, 1000)
        self.assertIsInstance(result, list)
        for product in result:
            self.check_keys(product, PRODUCT_KEYS)
        prices = [p["price"] for p in result]
        self.assertEqual(prices, sorted(prices))

    def test_build_index_gives_back_none(self):
        self.assertIsNone(search.build_index(FakeDB()))

    def test_search_best_first(self):
        result = search.search(FakeDB(), "poetry", limit=5)
        self.assertIsInstance(result, dict)
        self.assertEqual(set(result), SEARCH_KEYS)
        for name, keys in (("pages", PAGE_RESULT_KEYS),
                           ("products", PRODUCT_RESULT_KEYS),
                           ("quotes", QUOTE_RESULT_KEYS)):
            rows = result[name]
            self.assertIsInstance(rows, list)
            self.assertLessEqual(len(rows), 5)
            for item in rows:
                self.check_keys(item, keys)
            scores = [r["score"] for r in rows]
            self.assertEqual(scores, sorted(scores, reverse=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
