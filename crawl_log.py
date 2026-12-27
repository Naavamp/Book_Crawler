"""Thread-safe crawl event logger.

Writes one JSON line per crawl event to crawl_log.jsonl. Open crawl-replay.html
(timeline of fetches) or crawl-graph.html (graph of pages) in a browser and load
that file to watch the crawl play back.

Every line has "event" (what kind of step it is) and "t" (seconds since reset()).

    start     once, at the start of the crawl (main thread)
              {"event": "start", "t": 0.0, "start": "http://...", "workers": 4,
               "max_pages": 2000, "delay": 0.2}

    fetch     after each fetch, good or failed (worker thread, from visit())
              {"event": "fetch", "t": 1.234, "worker": 2, "url": "http://...",
               "status": 200, "ms": 340, "workers": 4}

    page      after the main thread has handled one finished page (from crawl())
              {"event": "page", "t": 1.25, "url": "http://...", "parent": "http://..." or null,
               "status": 200, "type": "text", "title": "...", "links": 12, "new_links": 5,
               "queue": 37, "saved": {"page": 1, "title": 1, "text": 1, "link": 5},
               "counts": {"pages": 10, "external": 2, "broken": 0}}
              type is "text", "product" or "broken".

    external  each unapproved link, which is not followed (main thread)
              {"event": "external", "t": 1.25, "url": "https://...", "parent": "http://..."}

Lines written before "event" existed have no "event" key; readers treat them as fetch lines.
"""
import json
import threading
import time
import logging

LOG_FILE = "crawl_log.jsonl"

_lock = threading.Lock()   # only one thread writes to the file at a time
_t0 = time.time()          # time zero for the replay
_workers = None

logger = logging.getLogger(__name__)


def reset(path=LOG_FILE, workers=None):
    """Clear the log, restart the clock, and optionally record configured worker capacity."""
    global _t0, _workers
    with _lock:
        _t0 = time.time()
        _workers = workers
        open(path, "w").close()


def _write(event, path=LOG_FILE):
    """Write one event as one JSON line. Adds "t" (seconds since reset) if it is missing."""
    if "t" not in event:
        event["t"] = round(time.time() - _t0, 3)
    line = json.dumps(event) + "\n"
    with _lock:
        with open(path, "a", encoding="utf-8") as f:
            f.write(line)


def log_start(start, workers, max_pages, delay, path=LOG_FILE):
    """Call once, right after reset(), with the settings the crawl uses."""
    _write({"event": "start", "start": start, "workers": workers,
            "max_pages": max_pages, "delay": delay}, path)


def log_fetch(worker, url, status, started, path=LOG_FILE):
    """Call right after a page is fetched, whether it worked or failed.

    worker  -- the worker's number, 1 to settings.workers
    url     -- the page that was fetched
    status  -- HTTP status code (use 500 if the fetch raised an exception)
    started -- time.time() taken just before the fetch began
    """
    if status == 0:
        logger.warning("No response from %s", url)

    event = {
        "event": "fetch",
        "t": round(started - _t0, 3),
        "worker": worker,
        "url": url,
        "status": status,
        "ms": round((time.time() - started) * 1000),
    }
    if _workers is not None:
        event["workers"] = _workers
    _write(event, path)


def log_page(url, parent, status, kind, title, links, new_links, queue, saved, counts, path=LOG_FILE):
    """Call on the main thread, after crawl() has handled one finished page.

    parent    -- the page this url was first found on, or None for the start page
    kind      -- "text", "product" or "broken"
    links     -- how many links were found on the page
    new_links -- how many of them were added to the queue
    queue     -- how many pages are waiting, after adding the new ones
    saved     -- what was saved for this page, such as {"page": 1, "title": 1, "link": 5}
    counts    -- the crawl's counts so far; copied, so later changes do not alter the line
    """
    if title:
        if len(title) > 255:
            logger.warning("Long title (%s characters): %s", len(title), url)

        if any(not char.isprintable() or char == "\ufffd" for char in title):
            logger.warning("Unusual character in title: %s", url)

    _write({"event": "page", "url": url, "parent": parent, "status": status, "type": kind,
            "title": title, "links": links, "new_links": new_links, "queue": queue,
            "saved": dict(saved), "counts": dict(counts)}, path)


def log_external(url, parent, path=LOG_FILE):
    """Call on the main thread for each unapproved link (it is not followed)."""
    _write({"event": "external", "url": url, "parent": parent}, path)
