"""Tests for link_map.py (Team A). Run from the repo folder:

    python -m unittest tests.test_link_map -v

No database needed: FakeDB gives back made-up links.
"""
import unittest

from link_map import top_linked

HOME, POETRY, TRAVEL, BOOK = "http://a.com/", "http://a.com/poetry", "http://a.com/travel", "http://a.com/book"


class FakeDB:
    def __init__(self, links):
        self.links = links

    def get_links(self):
        return self.links


# HOME is linked to 3 times, POETRY 2 times, BOOK once.
LINKS = [(HOME, POETRY), (POETRY, HOME), (POETRY, BOOK), (BOOK, HOME), (BOOK, POETRY), (TRAVEL, HOME)]


class TestTopLinked(unittest.TestCase):
    def test_most_linked_first(self):
        self.assertEqual(top_linked(FakeDB(LINKS), 10), [(HOME, 3), (POETRY, 2), (BOOK, 1)])

    def test_gives_back_only_n(self):
        self.assertEqual(top_linked(FakeDB(LINKS), 2), [(HOME, 3), (POETRY, 2)])

    def test_counts_links_to_a_page_not_from_it(self):
        # TRAVEL links to HOME, but nothing links to TRAVEL
        self.assertNotIn(TRAVEL, [url for url, count in top_linked(FakeDB(LINKS), 10)])

    def test_link_found_twice_counts_twice(self):
        self.assertEqual(top_linked(FakeDB([(HOME, BOOK), (HOME, BOOK)]), 5), [(BOOK, 2)])

    def test_ties_are_in_url_order(self):
        links = [(HOME, TRAVEL), (HOME, BOOK), (HOME, POETRY)]
        self.assertEqual(top_linked(FakeDB(links), 5), [(BOOK, 1), (POETRY, 1), (TRAVEL, 1)])

    def test_no_links_yet(self):
        self.assertEqual(top_linked(FakeDB([]), 5), [])

    def test_asking_for_none(self):
        self.assertEqual(top_linked(FakeDB(LINKS), 0), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)