"""Tests for the crawl log (issue #28). Run from the repo folder:

    python -m unittest tests/test_part4_crawl_log.py -v

Each test runs in its own temporary folder, so crawl_log.jsonl never lands in the project.
(The log functions take path=LOG_FILE as a default, which Python fixes when the function
is defined, so changing crawl_log.LOG_FILE in a test would not move the file.)
"""
import json
import os
import tempfile
import threading
import time
import unittest
from unittest import mock

import crawl_log
import crawler
from tests.test_part4_crawler import (
    BOOK1, BOOK2, MISSING, POETRY, FakeDB, FakeFetcher,
    fake_find_links, fake_read_page, fake_settings
)
from tests.test_part4_crawler import START as SITE_START, OUTSIDE as SITE_OUTSIDE

START = "http://books.toscrape.com/index.html"
BOOK = "http://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
OUTSIDE = "https://www.example.com/about"


class LogTest(unittest.TestCase):
    def setUp(self):
        self.old_dir = os.getcwd()
        self.folder = tempfile.TemporaryDirectory()
        os.chdir(self.folder.name)
        crawl_log.reset()

    def tearDown(self):
        crawl_log.reset(workers=None)  # leave no worker count behind for other tests
        os.chdir(self.old_dir)
        self.folder.cleanup()

    def lines(self):
        with open(crawl_log.LOG_FILE, encoding="utf-8") as f:
            return [json.loads(line) for line in f]

    def log_a_page(self, **changes):
        args = dict(
            url=BOOK, parent=START, status=200, kind="text",
            title="A Light in the Attic",
            links=12, new_links=5, queue=37,
            saved={"page": 1, "title": 1, "text": 1, "link": 5},
            counts={"pages": 10, "external": 2, "broken": 0}
        )
        args.update(changes)
        crawl_log.log_page(**args)
        return args


class TestReset(LogTest):
    def test_reset_empties_the_file(self):
        crawl_log.log_external(OUTSIDE, START)
        crawl_log.reset()
        self.assertEqual(self.lines(), [])


class TestStart(LogTest):
    def test_start_line(self):
        crawl_log.log_start(START, 4, 2000, 0.2)
        [line] = self.lines()
        self.assertEqual(line["event"], "start")
        self.assertEqual(
            (line["start"], line["workers"], line["max_pages"], line["delay"]),
            (START, 4, 2000, 0.2)
        )


class TestFetch(LogTest):
    def test_fetch_line_has_event_and_old_fields(self):
        crawl_log.log_fetch(2, BOOK, 200, time.time())
        [line] = self.lines()
        self.assertEqual(line["event"], "fetch")
        self.assertEqual(
            (line["worker"], line["url"], line["status"]),
            (2, BOOK, 200)
        )
        self.assertIn("ms", line)
        self.assertIn("t", line)

    def test_fetch_records_workers_after_reset(self):
        crawl_log.reset(workers=4)
        crawl_log.log_fetch(1, BOOK, 200, time.time())
        self.assertEqual(self.lines()[0]["workers"], 4)

    def test_fetch_t_is_when_the_fetch_started(self):
        started = time.time()
        time.sleep(0.05)
        crawl_log.log_fetch(1, BOOK, 200, started)
        line = self.lines()[0]
        self.assertGreaterEqual(line["ms"], 40)
        self.assertLess(line["t"], 0.05 + 0.5)


class TestPage(LogTest):
    def test_page_line_has_every_field(self):
        args = self.log_a_page()
        [line] = self.lines()
        self.assertEqual(line["event"], "page")
        self.assertEqual(line["type"], "text")

        for key in (
                "url", "parent", "status", "title", "links",
                "new_links", "queue", "saved", "counts"
        ):
            self.assertEqual(line[key], args[key], key)

    def test_start_page_has_no_parent(self):
        self.log_a_page(url=START, parent=None)
        self.assertIsNone(self.lines()[0]["parent"])

    def test_broken_page(self):
        self.log_a_page(
            status=404, kind="broken", title=None,
            links=0, new_links=0
        )
        line = self.lines()[0]
        self.assertEqual(
            (line["status"], line["type"], line["title"]),
            (404, "broken", None)
        )

    def test_counts_and_saved_are_copies(self):
        counts = {"pages": 1, "external": 0, "broken": 0}
        saved = {"page": 1}

        crawl_log.log_page(
            BOOK, START, 200, "text", "t", 0, 0, 0, saved, counts
        )

        counts["pages"] = 99
        saved["link"] = 7

        crawl_log.log_page(
            BOOK, START, 200, "text", "t", 0, 0, 0, saved, counts
        )

        first, second = self.lines()
        self.assertEqual(first["counts"]["pages"], 1)
        self.assertNotIn("link", first["saved"])
        self.assertEqual(second["counts"]["pages"], 99)

    def test_title_with_odd_characters(self):
        title = 'Caf\u00e9 \u00a351.77 "quoted" <b>bold</b>\nnew line'
        self.log_a_page(title=title)
        self.assertEqual(self.lines()[0]["title"], title)


class TestExternal(LogTest):
    def test_external_line(self):
        crawl_log.log_external(OUTSIDE, START)
        [line] = self.lines()
        self.assertEqual(
            (line["event"], line["url"], line["parent"]),
            ("external", OUTSIDE, START)
        )


class TestEveryLine(LogTest):
    def test_every_line_has_event_and_t_in_order_written(self):
        crawl_log.log_start(START, 4, 2000, 0.2)
        crawl_log.log_fetch(1, START, 200, time.time())
        self.log_a_page(url=START, parent=None)
        crawl_log.log_external(OUTSIDE, START)

        lines = self.lines()

        self.assertEqual(
            [line["event"] for line in lines],
            ["start", "fetch", "page", "external"]
        )

        for line in lines:
            self.assertIsInstance(line["t"], (int, float))
            self.assertGreaterEqual(line["t"], 0)

    def test_many_threads_write_whole_lines(self):
        def work(worker):
            for i in range(100):
                crawl_log.log_fetch(
                    worker, f"{START}?page={i}", 200, time.time()
                )

        threads = [
            threading.Thread(target=work, args=(w,))
            for w in range(1, 5)
        ]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        lines = self.lines()  # json.loads fails here if two lines got mixed together
        self.assertEqual(len(lines), 400)

        for worker in range(1, 5):
            self.assertEqual(
                sum(1 for line in lines if line["worker"] == worker),
                100
            )


class TestCrawlWritesLog(LogTest):
    """crawl() on the fake five-page site from tests/test_part4_crawler.py writes the right lines."""

    def setUp(self):
        super().setUp()

        # Swap the real fetcher and parsers inside crawler.py for the fake site's ones.
        # Use the fake site's starting URL instead of the real multi-site settings.
        patches = [
            mock.patch("crawler.find_links", fake_find_links),
            mock.patch("crawler.read_page", fake_read_page),
            mock.patch("crawler.make_fetcher", lambda url: FakeFetcher()),
            mock.patch("crawler.CrawlSettings", side_effect=fake_settings)
        ]

        for p in patches:
            p.start()
            self.addCleanup(p.stop)

        self.counts = crawler.crawl(
            FakeDB(), {"pages": 0, "external": 0, "broken": 0}
        )

        self.all_lines = self.lines()

    def of(self, event):
        return [
            line for line in self.all_lines
            if line["event"] == event
        ]

    def test_one_start_line_first(self):
        self.assertEqual(self.all_lines[0]["event"], "start")
        self.assertEqual(len(self.of("start")), 1)
        self.assertEqual(self.all_lines[0]["start"], SITE_START)

    def test_one_fetch_and_one_page_line_per_page(self):
        visited = [SITE_START, POETRY, BOOK1, BOOK2, MISSING]

        self.assertEqual(
            sorted(line["url"] for line in self.of("fetch")),
            sorted(visited)
        )

        self.assertEqual(
            sorted(line["url"] for line in self.of("page")),
            sorted(visited)
        )

    def test_parents_form_the_crawl_tree(self):
        parents = {
            line["url"]: line["parent"]
            for line in self.of("page")
        }

        self.assertEqual(
            parents,
            {
                SITE_START: None,
                POETRY: SITE_START,
                BOOK1: SITE_START,
                BOOK2: POETRY,
                MISSING: BOOK2
            }
        )

    def test_types(self):
        kinds = {
            line["url"]: line["type"]
            for line in self.of("page")
        }

        self.assertEqual(kinds[MISSING], "broken")

        self.assertEqual(
            {kinds[url] for url in kinds if url != MISSING},
            {"text"}
        )

    def test_external_line(self):
        self.assertEqual(
            [(line["url"], line["parent"]) for line in self.of("external")],
            [(SITE_OUTSIDE, SITE_START)]
        )

    def test_start_page_details(self):
        [line] = [
            line for line in self.of("page")
            if line["url"] == SITE_START
        ]

        # START links to itself, POETRY, BOOK1 and OUTSIDE:
        # 2 go on the queue, all 4 link occurrences are saved.
        self.assertEqual(
            (line["links"], line["new_links"]),
            (4, 2)
        )

        self.assertEqual(
            line["saved"],
            {"page": 1, "title": 1, "text": 1, "link": 4}
        )

    def test_broken_page_saves_only_the_page(self):
        [line] = [
            line for line in self.of("page")
            if line["url"] == MISSING
        ]

        self.assertEqual(line["saved"], {"page": 1})

        self.assertEqual(
            (line["links"], line["new_links"]),
            (0, 0)
        )

    def test_last_page_line_has_the_final_counts(self):
        self.assertEqual(
            self.of("page")[-1]["counts"],
            self.counts
        )

        self.assertEqual(
            self.counts,
            {"pages": 4, "external": 1, "broken": 1}
        )

    def test_queue_is_empty_at_the_end(self):
        self.assertEqual(self.of("page")[-1]["queue"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)