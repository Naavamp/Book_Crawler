"""Watch a crawl while it runs, and compare different numbers of worker threads.

Run it from the repo folder:
    python live_view.py
    python live_view.py http://localhost:8001/      (also offer this start page)
Then open http://localhost:8000/crawl-live.html (it opens by itself if it can).

The page starts with the values in settings.py. Change the start page, the number of
workers, the delay or the page limit, then press Start. The run fetches pages on worker
threads, reads them with the class parsers (parsers.py) and writes crawl_log.jsonl,
and the page shows each page as a worker finishes it.

Every run follows the class crawl rules:
- it checks robots.txt before each fetch (urllib.robotparser),
- it sends a user agent that names the class project,
- it waits at least 1 second between requests, across all workers together,
- it stays inside the start page's section: same host and same path prefix,
- it fetches and saves at most max_pages pages; Stop ends it cleanly.

Tick "Save to the database" to have the run use GeneralDB from general_database.py.
That box stays off until GeneralDB is built. Left unticked, nothing is saved.
"""
import json
import os
import sys
import threading
import time
import webbrowser
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from urllib.robotparser import RobotFileParser

import requests

import crawl_log
from parsers import find_links, read_page
from settings import CrawlSettings, make_fetcher

PORT = 8000
PAGE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crawl-live.html")
USER_AGENT = "TouroMCON364-BookCrawler/1.0 (class project; live_view.py)"

# The sites the class may crawl. The start page in settings.py, and any start page
# given on the command line, are added to this list.
SITES = [
    "https://books.toscrape.com/index.html",
    "https://quotes.toscrape.com/",
    "https://sandbox.oxylabs.io/products",
    "https://webscraper.io/test-sites/e-commerce/static",
    "https://realpython.github.io/fake-jobs/",
]
DEFAULTS = {name: getattr(CrawlSettings, name) for name in ("start", "workers", "delay", "max_pages")}
DEFAULTS["delay"] = max(1.0, DEFAULTS["delay"])  # the class rule: at least 1 second
DEFAULTS["max_pages"] = min(500, DEFAULTS["max_pages"])
if DEFAULTS["start"] not in SITES:
    SITES.insert(0, DEFAULTS["start"])
LIMITS = {"workers": (1, 20), "delay": (1.0, 5.0), "max_pages": (10, 500)}

# Kept on the server, so reloading the page mid-run loses nothing.
state = {"running": False, "stop": False, "runs": []}
state_lock = threading.Lock()


class NoDatabase:
    """Stands in for the database. Every save does nothing."""
    def save_page(self, *args): pass
    def save_link(self, *args): pass
    def save_title(self, *args): pass
    def save_text(self, *args): pass
    def commit(self): pass


DB_METHODS = ("save_page", "save_link", "save_title", "save_text", "commit")


def database_check():
    """Whether a run can save to the class database yet, and if not, why not."""
    try:
        from general_database import GeneralDB
    except Exception as e:
        return False, f"general_database.py does not load: {e}"
    missing = [m for m in DB_METHODS if not hasattr(GeneralDB, m)]
    if "__init__" not in GeneralDB.__dict__:
        missing.insert(0, "__init__ (connecting)")
    if missing:
        return False, ("saving is off because GeneralDB is not built yet (missing: "
                       + ", ".join(missing) + ").")
    return True, f"GeneralDB is ready. A saved run connects to CrawlSettings.db_file ({CrawlSettings.db_file})."


def in_section(url, start):
    """True when url is on the start page's host and under its path.
    https://sandbox.oxylabs.io/products allows /products and /products/..., not /other."""
    s, u = urlparse(start), urlparse(url)
    if (u.scheme, u.netloc) != (s.scheme, s.netloc):
        return False
    path = s.path or "/"
    if "." in path.rsplit("/", 1)[-1]:   # .../index.html: its folder is the section
        prefix = path.rsplit("/", 1)[0] + "/"
    else:                                # /products or /fake-jobs/
        prefix = path.rstrip("/") + "/"
    return u.path == prefix.rstrip("/") or (u.path or "/").startswith(prefix)


class Robots:
    """Reads each site's robots.txt once, and answers whether a url may be fetched."""
    def __init__(self):
        self.parsers = {}

    def allowed(self, url):
        parts = urlparse(url)
        if parts.scheme not in ("http", "https"):
            return True
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self.parsers:
            parser = RobotFileParser()
            try:
                r = requests.get(origin + "/robots.txt", headers={"User-Agent": USER_AGENT}, timeout=10)
                if r.status_code in (401, 403):
                    parser.disallow_all = True
                elif r.status_code == 200:
                    parser.parse(r.text.splitlines())
                else:
                    parser.allow_all = True       # no robots.txt: everything is allowed
            except requests.RequestException:
                parser.allow_all = True
            self.parsers[origin] = parser
        return self.parsers[origin].can_fetch(USER_AGENT, url)


class Gate:
    """Lets requests start one at a time, at least `delay` seconds apart, across all workers."""
    def __init__(self, delay):
        self.delay = delay
        self.lock = threading.Lock()
        self.next_time = 0.0

    def wait(self):
        with self.lock:
            now = time.monotonic()
            go = max(now, self.next_time)
            self.next_time = go + self.delay
        while time.monotonic() < go and not state["stop"]:   # short naps, so Stop is quick
            time.sleep(min(0.1, go - time.monotonic()))


_worker = threading.local()


def fetch_page(url, gate, numbers):
    """Runs on a worker thread. Returns {"url", "status", "links", "title", "text"},
    or None if Stop was pressed before the fetch began."""
    if getattr(_worker, "numbers", None) is not numbers:   # first page on this thread in this run
        with numbers["lock"]:
            numbers["next"] += 1
            _worker.number = numbers["next"]
        _worker.numbers = numbers
    gate.wait()
    if state["stop"]:
        return None          # Stop was pressed while waiting: not fetched, so not saved
    started = time.time()
    if url.startswith("file:"):
        status, html = make_fetcher(url).fetch(url)
    else:
        try:
            r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=10)
            status = r.status_code
            r.encoding = "utf-8"
            html = r.text if status == 200 else None
        except requests.RequestException:
            status, html = 0, None
    crawl_log.log_fetch(_worker.number, url, status, started)
    page = {"url": url, "status": status, "links": [], "title": None, "text": None}
    if status == 200:
        parsed = read_page(html, url)
        page["title"], page["text"] = parsed["title"], parsed["text"]
        page["links"] = find_links(html, url)
    return page


def crawl_run(chosen, db, run):
    """The crawl loop. Only this thread touches the frontier, the counts and the database.
    It stops starting fetches at max_pages or when Stop is pressed, lets the fetches
    already started finish and saves them, then commits. A page that was never
    fetched is never saved or counted."""
    start, limit = chosen["start"], chosen["max_pages"]
    gate, robots = Gate(chosen["delay"]), Robots()
    numbers = {"next": 0, "lock": threading.Lock()}
    frontier, seen, pending = deque([start]), {start}, set()
    started = 0

    def may_start():
        return frontier and started < limit and not state["stop"]

    with ThreadPoolExecutor(max_workers=chosen["workers"]) as pool:
        while pending or may_start():
            while may_start() and len(pending) < chosen["workers"]:
                url = frontier.popleft()
                if not robots.allowed(url):
                    run["blocked"] += 1
                    continue
                started += 1
                pending.add(pool.submit(fetch_page, url, gate, numbers))
            if not pending:
                break
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            for future in done:
                page = future.result()
                if page is None:
                    continue
                db.save_page(page["url"], page["status"], page["title"], page["text"])
                if page["status"] != 200:
                    run["broken"] += 1
                    continue
                run["pages"] += 1
                if page["title"] is not None:
                    db.save_title(page["title"])
                if page["text"] is not None:
                    db.save_text(page["text"])
                for link in page["links"]:
                    db.save_link(page["url"], link)   # every time it is found
                    if not in_section(link, start):
                        run["outside"] += 1
                    elif link not in seen:
                        seen.add(link)
                        frontier.append(link)
    db.commit()


def run_crawl(chosen, save, run, db=None):
    """Runs one crawl on a background thread and records how it ended in `run`."""
    began = time.time()
    try:
        if db is None:
            if save:
                from general_database import GeneralDB
                db = GeneralDB(CrawlSettings.db_file)
            else:
                db = NoDatabase()
        crawl_run(chosen, db, run)
        run["status"] = "stopped" if state["stop"] else "done"
    except Exception as e:
        run["status"] = "failed"
        run["error"] = f"{type(e).__name__}: {e}"
    finally:
        run["seconds"] = round(time.time() - began, 1)
        with state_lock:
            state["running"] = False


def read_log():
    """Every line of crawl_log.jsonl written so far, as a list of dicts."""
    events = []
    try:
        with open(crawl_log.LOG_FILE, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        events.append(json.loads(line))
                    except ValueError:
                        pass  # a line still being written
    except FileNotFoundError:
        pass
    return events


class Handler(BaseHTTPRequestHandler):
    """Serves the page and the /status, /start and /stop routes. No other file is ever sent."""
    def log_message(self, *args):
        pass  # keep the terminal quiet

    def send_body(self, body, kind, code=200):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, data, code=200):
        self.send_body(json.dumps(data).encode("utf-8"), "application/json", code)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/status":
            self.send_json({"running": state["running"], "runs": state["runs"],
                            "events": read_log(), "sites": SITES,
                            "settings": DEFAULTS, "limits": LIMITS,
                            "database": dict(zip(("ready", "reason"), database_check()))})
        elif path in ("/", "/crawl-live.html"):
            with open(PAGE_FILE, "rb") as f:
                self.send_body(f.read(), "text/html; charset=utf-8")
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/stop":
            state["stop"] = True
            self.send_json({"ok": True})
            return
        if url.path != "/start":
            self.send_json({"error": "not found"}, 404)
            return
        try:
            chosen = {
                "start": query["start"][0],
                "workers": int(query["workers"][0]),
                "delay": float(query["delay"][0]),
                "max_pages": int(query["max_pages"][0]),
            }
        except (KeyError, ValueError):
            chosen = None
        bad = chosen is None or chosen["start"] not in SITES or any(
            not low <= chosen[name] <= high for name, (low, high) in LIMITS.items())
        if bad:
            self.send_json({"error": "Pick a listed site. Workers 1 to 20, delay 1 to 5 seconds, pages 10 to 500."}, 400)
            return
        save = query.get("save", ["0"])[0] == "1"
        if save and not database_check()[0]:
            self.send_json({"error": "Can't save yet: " + database_check()[1]}, 400)
            return
        with state_lock:
            if state["running"]:
                self.send_json({"error": "a crawl is already running"}, 409)
                return
            state.update(running=True, stop=False)
            run = {"site": urlparse(chosen["start"]).netloc, "workers": chosen["workers"],
                   "delay": chosen["delay"], "max_pages": chosen["max_pages"], "saved": save,
                   "status": "running", "pages": 0, "broken": 0, "outside": 0, "blocked": 0,
                   "seconds": 0.0, "error": None}
            state["runs"].append(run)
        crawl_log.reset(workers=chosen["workers"])  # clear the last run's lines before the page reads again
        threading.Thread(target=run_crawl, args=(chosen, save, run), daemon=True).start()
        self.send_json({"ok": True})


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    for extra in sys.argv[1:]:
        if extra not in SITES:
            SITES.insert(0, extra)
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    address = f"http://localhost:{PORT}/crawl-live.html"
    print(f"Live crawl view: {address}   (Ctrl+C to stop)")
    try:
        webbrowser.open(address)
    except Exception:
        pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
