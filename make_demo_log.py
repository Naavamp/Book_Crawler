"""Makes a real crawl_log.jsonl to load into crawler_graph.html, with no database.

Runs the real crawler.crawl() on a small part of a site and writes crawl_log.jsonl
in the folder you run it from. Nothing is saved anywhere else: the database is a
fake that only counts what it is given.

    python make_demo_log.py
    python make_demo_log.py --pages 60 --per-page 4

It keeps to the class crawl rules: it checks robots.txt, waits at least 1 second
between requests with one worker, sends a user agent that names the class project,
and stops adding pages at --pages.

How the limit works without changing crawler.py: the links each page gives back are
cut down before crawl() sees them. Every page keeps its links to other sites and to
pages already chosen, plus at most --per-page new pages, until --pages pages are chosen.
So the "links" number in the log counts the links that were kept, not every link on the page.
"""
import argparse
import threading
import urllib.robotparser
from unittest import mock
from urllib.parse import urljoin, urlparse

import crawler
import fetch
import parsers
from settings import CrawlSettings

USER_AGENT = getattr(CrawlSettings, "user_agent", "BookCrawlerClassProject/1.0 (school project)")


class CountingDB:
    """Stands in for GeneralDB: takes the same calls and only counts them."""

    def __init__(self):
        self.rows = {"pages": 0, "links": 0, "title": 0, "text": 0}

    def save_page(self, url, status, title=None, text=None): self.rows["pages"] += 1
    def save_link(self, from_url, to_url): self.rows["links"] += 1
    def save_title(self, title): self.rows["title"] += 1
    def save_text(self, text): self.rows["text"] += 1
    def count(self, table): return self.rows.get(table, 0)
    def commit(self): pass


def make_limited_find_links(start, pages, per_page, robots):
    """A find_links that keeps the crawl to `pages` pages, `per_page` new ones per page."""
    chosen = {start}
    lock = threading.Lock()   # find_links runs on worker threads
    host = urlparse(start).netloc

    def limited_find_links(html, url):
        kept, new = [], 0
        with lock:
            for link in parsers.find_links(html, url):
                if urlparse(link).netloc != host or link in chosen:
                    kept.append(link)
                elif len(chosen) < pages and new < per_page and robots.can_fetch(USER_AGENT, link):
                    chosen.add(link)
                    kept.append(link)
                    new += 1
        return kept

    return limited_find_links


def main():
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("--start", default=CrawlSettings().start, help="page to start from")
    ask.add_argument("--pages", type=int, default=40, help="most pages to visit (default 40)")
    ask.add_argument("--per-page", type=int, default=5, help="most new pages taken from one page (default 5)")
    ask.add_argument("--delay", type=float, default=1.0, help="seconds between requests (at least 1)")
    args = ask.parse_args()
    delay = max(args.delay, 1.0)

    robots = urllib.robotparser.RobotFileParser(urljoin(args.start, "/robots.txt"))
    try:
        robots.read()
    except OSError:
        robots.parse([])   # no robots.txt answer: nothing is disallowed

    real_get = fetch.requests.get

    def get_with_user_agent(url, **kwargs):
        kwargs.setdefault("headers", {})["User-Agent"] = USER_AGENT
        return real_get(url, **kwargs)

    with (mock.patch.object(CrawlSettings, "start", args.start),\
          mock.patch.object(CrawlSettings, "start_urls", (args.start,), create=True), \
          mock.patch.object(CrawlSettings, "workers", 1), \
         mock.patch.object(CrawlSettings, "delay", delay), \
         mock.patch.object(CrawlSettings, "max_pages", args.pages), \
         mock.patch.object(fetch.requests, "get", get_with_user_agent), \
         mock.patch.object(crawler, "find_links",
                           make_limited_find_links(args.start, args.pages, args.per_page, robots))):
        print(f"Crawling up to {args.pages} pages from {args.start} "
              f"({delay} s between requests)...")
        db = CountingDB()
        counts = crawler.crawl(db, {"pages": 0, "external": 0, "broken": 0})

    print("counts:", counts)
    print("rows the database was given:", db.rows)
    print("Wrote crawl_log.jsonl. Open crawler_graph.html and press 'Load crawl log'.")


if __name__ == "__main__":
    main()
