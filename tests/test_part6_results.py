"""Part 6 tests (general crawler). Run from the repo folder:

    python -m unittest tests/test_part6_results.py -v

save_totals(db, counts, path) writes counts and database totals.
load_totals(path) reads the JSON back into a dict.
check(totals) verifies that the database contains at least
pages + broken rows. Previous crawls may have saved more pages.
"""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from results import check, load_totals, save_totals


class FakeDB:
    """A fake GeneralDB that remembers which tables were counted."""

    def __init__(self, pages=12, links=40):
        self.numbers = {"pages": pages, "links": links}
        self.asked = []

    def count(self, table):
        self.asked.append(table)
        return self.numbers[table]


COUNTS = {"pages": 10, "external": 3, "broken": 2}


def run_check(totals):
    out = io.StringIO()
    with redirect_stdout(out):
        result = check(totals)
    return result, out.getvalue()


class TempFolderTest(unittest.TestCase):

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = str(Path(self.folder.name) / "totals.json")

    def tearDown(self):
        self.folder.cleanup()


class TestSaveTotals(TempFolderTest):

    def test_file_has_everything(self):
        save_totals(FakeDB(), COUNTS, self.path)
        with open(self.path, encoding="utf-8") as f:
            data = json.load(f)

        self.assertEqual(
            data,
            {**COUNTS, "pages_in_db": 12, "links_in_db": 40}
        )

    def test_numbers_come_from_db_count(self):
        save_totals(FakeDB(pages=7, links=99), COUNTS, self.path)
        data = load_totals(self.path)

        self.assertEqual(
            (data["pages_in_db"], data["links_in_db"]),
            (7, 99)
        )

    def test_asks_only_for_general_tables(self):
        db = FakeDB()
        save_totals(db, COUNTS, self.path)

        self.assertEqual(
            sorted(set(db.asked)),
            ["links", "pages"],
            "a general crawl has no books or categories tables"
        )

    def test_external_is_kept(self):
        save_totals(FakeDB(), COUNTS, self.path)
        self.assertEqual(load_totals(self.path)["external"], 3)

    def test_does_not_change_counts(self):
        counts = dict(COUNTS)
        save_totals(FakeDB(), counts, self.path)
        self.assertEqual(counts, COUNTS)

    def test_overwrites_old_file(self):
        Path(self.path).write_text(
            '{"old": true}', encoding="utf-8"
        )

        save_totals(FakeDB(), COUNTS, self.path)
        self.assertNotIn("old", load_totals(self.path))

    def test_file_is_indented_json(self):
        save_totals(FakeDB(), COUNTS, self.path)

        self.assertIn(
            '\n  "pages": 10',
            Path(self.path).read_text(encoding="utf-8")
        )

    def test_default_path_is_totals_json(self):
        old = os.getcwd()
        os.chdir(self.folder.name)

        try:
            save_totals(FakeDB(), COUNTS)
            self.assertEqual(load_totals()["pages_in_db"], 12)
        finally:
            os.chdir(old)


class TestLoadTotals(TempFolderTest):

    def test_reads_json(self):
        Path(self.path).write_text(
            '{"pages": 1, "broken": 0}', encoding="utf-8"
        )

        self.assertEqual(
            load_totals(self.path),
            {"pages": 1, "broken": 0}
        )

    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            load_totals(
                str(Path(self.folder.name) / "nope.json")
            )


class TestCheck(unittest.TestCase):

    def test_ok(self):
        totals = {
            "pages": 10,
            "broken": 2,
            "external": 3,
            "pages_in_db": 12,
            "links_in_db": 40
        }

        self.assertEqual(run_check(totals), (True, "ok\n"))

    def test_broken_pages_count_too(self):
        # Broken pages are saved as well.
        totals = {
            "pages": 10,
            "broken": 2,
            "pages_in_db": 10
        }

        self.assertEqual(
            run_check(totals),
            (False, "FAIL: 10 pages in the database, expected 12\n")
        )

    def test_additional_rows_from_previous_crawls(self):
        totals = {
            "pages": 5,
            "broken": 0,
            "pages_in_db": 6
        }

        self.assertEqual(run_check(totals), (True, "ok\n"))

    def test_external_does_not_matter(self):
        totals = {
            "pages": 5,
            "broken": 0,
            "external": 100,
            "pages_in_db": 5
        }

        self.assertEqual(run_check(totals), (True, "ok\n"))

    def test_empty_crawl(self):
        self.assertEqual(
            run_check({
                "pages": 0,
                "broken": 0,
                "pages_in_db": 0
            }),
            (True, "ok\n")
        )

    def test_does_not_change_totals(self):
        totals = {
            "pages": 5,
            "broken": 0,
            "pages_in_db": 5
        }

        run_check(totals)

        self.assertEqual(
            totals,
            {"pages": 5, "broken": 0, "pages_in_db": 5}
        )

    def test_missing_key_raises(self):
        with self.assertRaises(KeyError):
            run_check({"pages": 5, "broken": 0})

    def test_empty_crawl_with_existing_database(self):
        totals = {
            "pages": 0,
            "broken": 0,
            "pages_in_db": 100
        }

        self.assertEqual(run_check(totals), (True, "ok\n"))

    def test_small_crawl_with_large_existing_database(self):
        totals = {
            "pages": 10,
            "broken": 2,
            "pages_in_db": 2000
        }

        self.assertEqual(run_check(totals), (True, "ok\n"))


class TestMainFlow(TempFolderTest):
    """The last lines of main.py: save_totals, then check."""

    def test_good_crawl(self):
        save_totals(FakeDB(pages=12), COUNTS, self.path)

        self.assertEqual(
            run_check(load_totals(self.path)),
            (True, "ok\n")
        )

    def test_pages_missing_from_db(self):
        save_totals(FakeDB(pages=9), COUNTS, self.path)

        self.assertEqual(
            run_check(load_totals(self.path)),
            (False, "FAIL: 9 pages in the database, expected 12\n")
        )

    def test_crawl_with_previously_saved_pages(self):
        save_totals(FakeDB(pages=100), COUNTS, self.path)

        self.assertEqual(
            run_check(load_totals(self.path)),
            (True, "ok\n")
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
