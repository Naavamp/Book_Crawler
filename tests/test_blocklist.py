import unittest

from blocklist import is_blocked, is_approved


class TestBlocklist(unittest.TestCase):

    def test_blocks_title_word_in_url(self):
        self.assertTrue(is_blocked(
            "http://books.toscrape.com/catalogue/the-sex-lives-of-cannibals_123/index.html"
        ))

    def test_allows_ordinary_title(self):
        self.assertFalse(is_blocked(
            "http://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
        ))

    def test_does_not_match_inside_a_word(self):
        self.assertFalse(is_blocked(
            "http://books.toscrape.com/catalogue/a-history-of-sussex_5/index.html"
        ))


class TestApprovedSites(unittest.TestCase):

    def test_approved_books_site(self):
        self.assertTrue(is_approved(
            "https://books.toscrape.com/index.html"
        ))

    def test_approved_quotes_site(self):
        self.assertTrue(is_approved(
            "https://quotes.toscrape.com/"
        ))

    def test_unapproved_site(self):
        self.assertFalse(is_approved(
            "https://google.com/"
        ))

    def test_fake_approved_domain(self):
        self.assertFalse(is_approved(
            "https://books.toscrape.com.example.com/"
        ))

    def test_wikipedia_article(self):
        self.assertTrue(is_approved(
            "https://en.wikipedia.org/wiki/Python_(programming_language)"
        ))

    def test_wikipedia_special_page(self):
        self.assertFalse(is_approved(
            "https://en.wikipedia.org/wiki/Special:Random"
        ))

    def test_wikipedia_talk_page(self):
        self.assertFalse(is_approved(
            "https://en.wikipedia.org/wiki/Talk:Python"
        ))

    def test_wikipedia_edit_page(self):
        self.assertFalse(is_approved(
            "https://en.wikipedia.org/wiki/Python?action=edit"
        ))

    def test_wikipedia_history_page(self):
        self.assertFalse(is_approved(
            "https://en.wikipedia.org/wiki/Python?action=history"
        ))

    def test_wikipedia_non_article(self):
        self.assertFalse(is_approved(
            "https://en.wikipedia.org/w/index.php"
        ))

    def test_approved_webscraper_path(self):
        self.assertTrue(is_approved(
            "https://webscraper.io/test-sites/e-commerce/static"
        ))

    def test_unapproved_webscraper_path(self):
        self.assertFalse(is_approved(
            "https://webscraper.io/pricing"
        ))

    def test_approved_realpython_path(self):
        self.assertTrue(is_approved(
            "https://realpython.github.io/fake-jobs/"
        ))

    def test_unapproved_realpython_path(self):
        self.assertFalse(is_approved(
            "https://realpython.github.io/other-project/"
        ))

    def test_unsupported_protocol(self):
        self.assertFalse(is_approved(
            "ftp://books.toscrape.com/index.html"
        ))


if __name__ == "__main__":
    unittest.main(verbosity=2)