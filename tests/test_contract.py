"""Contract test. Run from the repo folder:  python -m unittest tests/test_contract.py -v

Checks that every function in docs/CONTRACTS.md exists, takes the agreed arguments,
and gives back the agreed shape. It passes on the stubs, and it must keep passing
as each team replaces its stubs with real code. It does not check that the answers
are right; each team's own tests do that.

Functions that need the database get a fake one, so this test needs no database."""
import inspect
import unittest

import crawler
import link_map
import products
import search

PRODUCT_KEYS = {"url": str, "name": str, "price": float, "in_stock": bool, "category": str}
RESULT_KEYS = {"url": str, "title": str, "score": (int, float), "preview": str}
PRODUCT_PAGE = "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
OTHER_PAGE = "https://books.toscrape.com/catalogue/category/books/poetry_23/index.html"


class FakeDB:
    """Answers any method with an empty result, so functions can be called."""
    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def arguments(function):
    return list(inspect.signature(function).parameters)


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
                self.assertEqual(arguments(function), names)

    def test_search_limit_defaults_to_10(self):
        self.assertEqual(inspect.signature(search.search).parameters["limit"].default, 10)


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
        extractor = products.make_extractor("<html></html>", PRODUCT_PAGE)
        self.assertIn(extractor.kind, ("product", "text"))
        self.assertTrue(callable(extractor.extract))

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
        self.assertIsInstance(result, list)
        self.assertLessEqual(len(result), 5)
        for item in result:
            self.check_keys(item, RESULT_KEYS)
        scores = [r["score"] for r in result]
        self.assertEqual(scores, sorted(scores, reverse=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
