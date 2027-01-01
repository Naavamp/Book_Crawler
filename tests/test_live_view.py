"""Tests for live_view.py. Run from the repo folder:  python -m pytest tests/test_live_view.py -q

Crawls a small set of saved pages (file: urls), so no network is needed."""
import os
import pathlib
import tempfile
import unittest

import crawl_log
import live_view


class RecordingDB:
    """Remembers every call, so a test can count what was saved."""
    def __init__(self):
        self.pages, self.links, self.commits = [], [], 0

    def save_page(self, url, status, title, text):
        self.pages.append((url, status))

    def save_link(self, from_url, to_url):
        self.links.append((from_url, to_url))

    def save_title(self, title): pass
    def save_text(self, text): pass

    def commit(self):
        self.commits += 1


def make_site(folder, count=30):
    """count pages in folder/site/, each linking to every other, plus one page outside."""
    site = pathlib.Path(folder, "site")
    site.mkdir()
    for i in range(count):
        links = "".join(f'<a href="p{j}.html">p{j}</a>' for j in range(count) if j != i)
        site.joinpath(f"p{i}.html").write_text(
            f"<html><head><title>Page {i}</title></head><body>{links}"
            f'<a href="../outside.html">out</a></body></html>', encoding="utf-8")
    pathlib.Path(folder, "outside.html").write_text("<html><title>Out</title></html>", encoding="utf-8")
    return site.joinpath("p0.html").as_uri()


def new_run():
    return {"pages": 0, "broken": 0, "outside": 0, "blocked": 0, "status": "running", "error": None}


class TestLiveView(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.start = make_site(self.tmp.name)
        self.old_log = crawl_log.LOG_FILE
        live_view.state.update(running=True, stop=False, runs=[])
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)   # crawl_log.jsonl goes in the temp folder

    def tearDown(self):
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def crawl(self, workers, max_pages):
        db, run = RecordingDB(), new_run()
        chosen = {"start": self.start, "workers": workers, "delay": 0.0, "max_pages": max_pages}
        live_view.run_crawl(chosen, False, run, db=db)
        return db, run

    def test_page_limit_is_exact(self):
        for workers in (1, 4, 20):
            with self.subTest(workers=workers):
                db, run = self.crawl(workers, 10)
                self.assertEqual(run["status"], "done")
                self.assertEqual(len(db.pages), 10)
                self.assertEqual(len({url for url, _ in db.pages}), 10)
                self.assertTrue(all(status == 200 for _, status in db.pages))
                self.assertEqual(run["pages"], 10)
                self.assertEqual(run["broken"], 0)
                self.assertEqual(db.commits, 1)

    def test_stays_in_the_section(self):
        db, run = self.crawl(4, 100)
        self.assertEqual(len(db.pages), 30)
        self.assertFalse(any(url.endswith("outside.html") for url, _ in db.pages))
        self.assertGreater(run["outside"], 0)

    def test_stop_saves_nothing_unfetched(self):
        live_view.state["stop"] = True
        db, run = self.crawl(4, 10)
        self.assertEqual(db.pages, [])
        self.assertEqual(run["broken"], 0)
        self.assertEqual(run["status"], "stopped")

    def test_error_marks_the_run_failed(self):
        class BrokenDB(RecordingDB):
            def save_page(self, *args):
                raise RuntimeError("boom")
        run = new_run()
        live_view.run_crawl({"start": self.start, "workers": 2, "delay": 0.0, "max_pages": 10},
                            False, run, db=BrokenDB())
        self.assertEqual(run["status"], "failed")
        self.assertIn("boom", run["error"])
        self.assertFalse(live_view.state["running"])


class TestSection(unittest.TestCase):
    def test_paths(self):
        cases = [
            ("https://sandbox.oxylabs.io/products", "https://sandbox.oxylabs.io/products/2", True),
            ("https://sandbox.oxylabs.io/products", "https://sandbox.oxylabs.io/products", True),
            ("https://sandbox.oxylabs.io/products", "https://sandbox.oxylabs.io/login", False),
            ("https://realpython.github.io/fake-jobs/", "https://realpython.github.io/other/", False),
            ("https://books.toscrape.com/index.html", "https://books.toscrape.com/catalogue/x.html", True),
            ("https://books.toscrape.com/index.html", "https://quotes.toscrape.com/", False),
        ]
        for start, url, expected in cases:
            with self.subTest(url=url):
                self.assertEqual(live_view.in_section(url, start), expected)


if __name__ == "__main__":
    unittest.main()
