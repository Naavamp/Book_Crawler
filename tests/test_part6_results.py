"""Extra Part 6 tests for results.py (generated). Run from the repo folder:

    python -m unittest tests/test_part6_results_generated.py -v

These add to tests/test_part6_results.py. They check the contract in README.md:
  save_totals(db, counts, path)  writes counts + books_in_db + categories_in_db (from db.count)
  load_totals(path)              reads the JSON back into a dict
  check(totals, books, categories) prints "ok" / "FAIL: <b> books, <c> categories", returns True/False
"""
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from results import check, load_totals, save_totals


class RecordingDB:
    """A fake BookDB that remembers which tables were counted."""

    def __init__(self, books=1000, categories=50):
        self.numbers = {"books": books, "categories": categories}
        self.asked = []

    def count(self, table):
        self.asked.append(table)
        return self.numbers[table]


COUNTS = {"pages": 1100, "books": 1000, "external": 2, "broken": 0}


def run_check(*args, **kwargs):
    out = io.StringIO()
    with redirect_stdout(out):
        result = check(*args, **kwargs)
    return result, out.getvalue()


class TempFolderTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = str(Path(self.folder.name) / "totals.json")

    def tearDown(self):
        self.folder.cleanup()


class TestSaveTotals(TempFolderTest):
    def test_numbers_come_from_db_count_not_counts(self):
        # The database numbers must come from db.count, not from counts.
        save_totals(RecordingDB(books=987, categories=49), COUNTS, self.path)
        data = load_totals(self.path)
        self.assertEqual(data["books_in_db"], 987)
        self.assertEqual(data["categories_in_db"], 49)

    def test_counts_without_db_keys_is_fine(self):
        # counts from crawl() has only pages, books, external, broken.
        try:
            save_totals(RecordingDB(), COUNTS, self.path)
        except KeyError as e:
            self.fail(f"save_totals looked for {e} in counts; use db.count instead")

    def test_asks_db_for_books_and_categories(self):
        db = RecordingDB()
        save_totals(db, COUNTS, self.path)
        self.assertIn("books", db.asked)
        self.assertIn("categories", db.asked)

    def test_counts_books_kept_separate_from_books_in_db(self):
        save_totals(RecordingDB(books=990), COUNTS, self.path)
        data = load_totals(self.path)
        self.assertEqual(data["books"], 1000, "counts['books'] must stay as it was")
        self.assertEqual(data["books_in_db"], 990)

    def test_extra_keys_in_counts_are_kept(self):
        counts = {**COUNTS, "seconds": 12.5}
        save_totals(RecordingDB(), counts, self.path)
        self.assertEqual(load_totals(self.path)["seconds"], 12.5)

    def test_empty_counts(self):
        save_totals(RecordingDB(3, 2), {}, self.path)
        self.assertEqual(load_totals(self.path), {"books_in_db": 3, "categories_in_db": 2})

    def test_does_not_change_counts(self):
        counts = dict(COUNTS)
        save_totals(RecordingDB(), counts, self.path)
        self.assertEqual(counts, COUNTS)
        self.assertNotIn("books_in_db", counts)

    def test_overwrites_old_file(self):
        Path(self.path).write_text('{"old": true, "books_in_db": 1}', encoding="utf-8")
        save_totals(RecordingDB(), COUNTS, self.path)
        data = load_totals(self.path)
        self.assertNotIn("old", data)
        self.assertEqual(data["books_in_db"], 1000)

    def test_file_is_indented_json(self):
        save_totals(RecordingDB(), COUNTS, self.path)
        text = Path(self.path).read_text(encoding="utf-8")
        self.assertEqual(json.loads(text), {**COUNTS, "books_in_db": 1000, "categories_in_db": 50})
        self.assertIn('\n  "pages": 1100', text, "use json.dump(..., indent=2)")

    def test_default_path_is_totals_json(self):
        old = os.getcwd()
        os.chdir(self.folder.name)
        try:
            save_totals(RecordingDB(), COUNTS)
            self.assertTrue(Path(self.folder.name, "totals.json").exists())
            self.assertEqual(load_totals()["categories_in_db"], 50)
        finally:
            os.chdir(old)

    def test_returns_nothing_needed(self):
        # main.py ignores the return value; it must not raise.
        save_totals(RecordingDB(), COUNTS, self.path)
        self.assertTrue(Path(self.path).exists())


class TestLoadTotals(TempFolderTest):
    def test_reads_any_json_dict(self):
        Path(self.path).write_text('{"books_in_db": 7, "categories_in_db": 3}', encoding="utf-8")
        self.assertEqual(load_totals(self.path), {"books_in_db": 7, "categories_in_db": 3})

    def test_returns_dict(self):
        save_totals(RecordingDB(), COUNTS, self.path)
        self.assertIsInstance(load_totals(self.path), dict)

    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            load_totals(str(Path(self.folder.name) / "nope.json"))

    def test_utf8(self):
        Path(self.path).write_text('{"note": "£51.77"}', encoding="utf-8")
        self.assertEqual(load_totals(self.path), {"note": "£51.77"})


class TestCheck(unittest.TestCase):
    def test_ok_returns_true(self):
        result, out = run_check({"books_in_db": 1000, "categories_in_db": 50})
        self.assertIs(result, True)
        self.assertEqual(out, "ok\n")

    def test_both_wrong(self):
        result, out = run_check({"books_in_db": 0, "categories_in_db": 0})
        self.assertIs(result, False)
        self.assertEqual(out, "FAIL: 0 books, 0 categories\n")

    def test_only_books_wrong(self):
        result, out = run_check({"books_in_db": 999, "categories_in_db": 50})
        self.assertIs(result, False)
        self.assertEqual(out, "FAIL: 999 books, 50 categories\n")

    def test_too_many_is_also_fail(self):
        result, out = run_check({"books_in_db": 1001, "categories_in_db": 50})
        self.assertIs(result, False)
        self.assertEqual(out, "FAIL: 1001 books, 50 categories\n")

    def test_custom_expected_numbers(self):
        result, out = run_check({"books_in_db": 20, "categories_in_db": 1}, books=20, categories=1)
        self.assertEqual((result, out), (True, "ok\n"))

    def test_custom_expected_numbers_by_position(self):
        result, out = run_check({"books_in_db": 20, "categories_in_db": 1}, 20, 1)
        self.assertEqual((result, out), (True, "ok\n"))

    def test_fail_prints_numbers_from_totals_not_expected(self):
        _, out = run_check({"books_in_db": 5, "categories_in_db": 2}, books=20, categories=1)
        self.assertEqual(out, "FAIL: 5 books, 2 categories\n")

    def test_ignores_other_keys(self):
        totals = {**COUNTS, "books": 3, "books_in_db": 1000, "categories_in_db": 50}
        self.assertEqual(run_check(totals), (True, "ok\n"))

    def test_does_not_change_totals(self):
        totals = {"books_in_db": 1000, "categories_in_db": 50}
        run_check(totals)
        self.assertEqual(totals, {"books_in_db": 1000, "categories_in_db": 50})

    def test_missing_key_raises(self):
        with self.assertRaises(KeyError):
            run_check({"books_in_db": 1000})


class TestMainFlow(TempFolderTest):
    """The last lines of main.py: save_totals, then check(load_totals())."""

    def test_full_site(self):
        save_totals(RecordingDB(1000, 50), COUNTS, self.path)
        self.assertEqual(run_check(load_totals(self.path)), (True, "ok\n"))

    def test_short_crawl(self):
        save_totals(RecordingDB(20, 1), {"pages": 21, "books": 20, "external": 0, "broken": 0}, self.path)
        self.assertEqual(run_check(load_totals(self.path)), (False, "FAIL: 20 books, 1 categories\n"))

class FakeDB:
    def count(self, table):
        return {"books": 1000, "categories": 50}[table]


class TestTotalsOriginal(TempFolderTest):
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


class TestCheckOriginal(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(run_check({"books_in_db": 1000, "categories_in_db": 50}), (True, "ok\n"))

    def test_fail(self):
        self.assertEqual(run_check({"books_in_db": 20, "categories_in_db": 1}),
                         (False, "FAIL: 20 books, 1 categories\n"))

    def test_fail_when_only_one_is_wrong(self):
        self.assertEqual(run_check({"books_in_db": 1000, "categories_in_db": 49}),
                         (False, "FAIL: 1000 books, 49 categories\n"))

if __name__ == "__main__":
    unittest.main(verbosity=2)