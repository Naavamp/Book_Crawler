import unittest

from blocklist import is_approved, is_blocked


class TestURLSafety(unittest.TestCase):

    def test_encoded_wikipedia_namespace(self):
        self.assertFalse(is_approved(
            "https://en.wikipedia.org/wiki/Special%3ARandom"
        ))

    def test_webscraper_wrong_path_prefix(self):
        self.assertFalse(is_approved(
            "https://webscraper.io/test-sites/e-commerce/static-other"
        ))

    def test_path_traversal(self):
        self.assertFalse(is_approved(
            "https://realpython.github.io/fake-jobs/../other-project/"
        ))

    def test_encoded_path_traversal(self):
        self.assertFalse(is_approved(
            "https://realpython.github.io/fake-jobs/%2e%2e/other-project/"
        ))

    def test_encoded_blocked_word(self):
        self.assertTrue(is_blocked(
            "https://books.toscrape.com/catalogue/%73ex_123/index.html"
        ))

    def test_unapproved_port(self):
        self.assertFalse(is_approved(
            "https://books.toscrape.com:8080/index.html"
        ))

    def test_malformed_url(self):
        self.assertFalse(is_approved("https://[invalid"))


if __name__ == "__main__":
    unittest.main(verbosity=2)