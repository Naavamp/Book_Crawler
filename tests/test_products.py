import unittest

from products import find_products


class FakeDB:
    def get_products(self):
        # Deliberately unsorted, like data coming back from storage.
        return [
            {"url": "/c", "name": "Book C", "price": 30.0, "in_stock": True, "category": "Fiction"},
            {"url": "/a", "name": "Book A", "price": 5.0, "in_stock": True, "category": "Fiction"},
            {"url": "/b", "name": "Book B", "price": 10.0, "in_stock": False, "category": "Poetry"},
            {"url": "/d", "name": "Book D", "price": 40.0, "in_stock": True, "category": "Poetry"},
        ]


class TestFindProducts(unittest.TestCase):
    def test_returns_range_cheapest_first_including_endpoints(self):
        results = find_products(FakeDB(), 10.0, 30.0)
        self.assertEqual(
            [(product["name"], product["price"]) for product in results],
            [("Book B", 10.0), ("Book C", 30.0)],
        )


if __name__ == "__main__":
    unittest.main()