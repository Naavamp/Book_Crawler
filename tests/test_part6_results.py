"""Part 6 tests. Run from the repo folder:  python -m unittest tests/test_part6_results.py -v"""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from results import check, load_totals, save_totals


class FakeDB:
    def count(self, table):
        return {"books": 1000, "categories": 50}[table]


COUNTS = {"pages": 1100, "books": 1000, "external": 2, "broken": 0}


class TestTotals(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = str(Path(self.folder.name) / "totals.json")

    def tearDown(self):
        self.folder.cleanup()

    def test_file_has_everything(self):
        save_totals(FakeDB(), COUNTS, self.path)
        with open(self.path, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data, {**COUNTS, "books_in_db": 1000, "categories_in_db": 50})

    def test_counts_not_changed(self):
        counts = dict(COUNTS)
        save_totals(FakeDB(), counts, self.path)
        self.assertEqual(counts, COUNTS, "copy counts before adding to it")

    def test_save_then_load(self):
        save_totals(FakeDB(), COUNTS, self.path)
        self.assertEqual(load_totals(self.path), {**COUNTS, "books_in_db": 1000, "categories_in_db": 50})


class TestCheck(unittest.TestCase):
    def run_check(self, totals):
        out = io.StringIO()
        with redirect_stdout(out):
            result = check(totals)
        return result, out.getvalue().strip()

    def test_ok(self):
        self.assertEqual(self.run_check({"books_in_db": 1000, "categories_in_db": 50}), (True, "ok"))

    def test_fail(self):
        self.assertEqual(self.run_check({"books_in_db": 20, "categories_in_db": 1}),
                         (False, "FAIL: 20 books, 1 categories"))

    def test_fail_when_only_one_is_wrong(self):
        self.assertEqual(self.run_check({"books_in_db": 1000, "categories_in_db": 49}),
                         (False, "FAIL: 1000 books, 49 categories"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
