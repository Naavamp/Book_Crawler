"""Watch the class crawler while it runs, and compare different numbers of worker threads.

Run it from the repo folder:
    python live_view.py
Then open http://localhost:8000/crawl-live.html (it opens by itself if it can).

The page starts with the values in settings.py. Change the start page, the number of
workers, the delay or the page limit, then press Start. It runs the real crawler
(crawler.py, fetch.py, parsers.py) with those settings for that run only,
and the page shows each page as a worker finishes it.
Tick "Save to the database" to have the run use GeneralDB from general_database.py.
Left unticked, nothing is saved, so the page works before the database part is done.
"""
import json
import os
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import crawl_log
import crawler
from settings import CrawlSettings

PORT = 8000
# The sites the class may crawl. The start page in settings.py is added to this list when the page loads.
SITES = [
    "https://books.toscrape.com/index.html",
    "https://quotes.toscrape.com/",
    "https://sandbox.oxylabs.io/products",
    "https://webscraper.io/test-sites/e-commerce/static",
    "https://realpython.github.io/fake-jobs/",
]
# What settings.py says, read once when this program starts. Each run changes these
# for that run only and puts them back after; settings.py itself is never changed.
DEFAULTS = {name: getattr(CrawlSettings, name) for name in ("start", "workers", "delay", "max_pages")}
if DEFAULTS["start"] not in SITES:
    SITES.insert(0, DEFAULTS["start"])
LIMITS = {"workers": (1, 20), "delay": (0.1, 2.0), "max_pages": (10, 500)}

state = {"running": False, "stop": False, "error": None}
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
        return False, "GeneralDB is missing: " + ", ".join(missing)
    if not str(getattr(CrawlSettings, "db_file", "") or "").startswith("postgres"):
        return False, "No database address: set DATABASE_URL in the .env file"
    return True, "GeneralDB is ready. Saving clears its tables first."


def run_crawl(chosen, save):
    """Runs the class crawler on a background thread with the chosen settings."""
    limit = chosen["max_pages"]
    real_visit = crawler.visit
    started = [0]
    count_lock = threading.Lock()

    def visit_with_limit(url):
        # Once the limit is reached (or Stop is pressed), the rest of the queue is
        # skipped without fetching, so the crawl ends quickly.
        with count_lock:
            skip = state["stop"] or started[0] >= limit
            if not skip:
                started[0] += 1
        if skip:
            return {"url": url, "status": -1, "links": [], "title": None, "text": None}
        return real_visit(url)

    for name, value in chosen.items():
        setattr(CrawlSettings, name, value)  # the class attribute, for this run only
    crawler.visit = visit_with_limit
    try:
        if save:
            from general_database import GeneralDB
            db = GeneralDB(CrawlSettings.db_file)
        else:
            db = NoDatabase()
        crawler.crawl(db, {"pages": 0, "external": 0, "broken": 0})
    except Exception as e:
        state["error"] = f"{type(e).__name__}: {e}"
    finally:
        crawler.visit = real_visit
        for name, value in DEFAULTS.items():
            setattr(CrawlSettings, name, value)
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


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass  # keep the terminal quiet

    def send_json(self, data, code=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/status":
            self.send_json({"running": state["running"], "error": state["error"],
                            "events": read_log(), "sites": SITES,
                            "settings": DEFAULTS, "limits": LIMITS,
                            "database": dict(zip(("ready", "reason"), database_check()))})
        elif path == "/":
            self.send_response(302)
            self.send_header("Location", "/crawl-live.html")
            self.end_headers()
        else:
            super().do_GET()

    def do_POST(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/stop":
            state["stop"] = True
            self.send_json({"ok": True})
            return
        if url.path != "/start":
            self.send_json({"error": "unknown"}, 404)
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
            self.send_json({"error": "Pick a listed site. Workers 1 to 20, delay 0.1 to 2 seconds, pages 10 to 500."}, 400)
            return
        save = query.get("save", ["0"])[0] == "1"
        if save and not database_check()[0]:
            self.send_json({"error": "Can't save yet. " + database_check()[1]}, 400)
            return
        with state_lock:
            if state["running"]:
                self.send_json({"error": "a crawl is already running"}, 409)
                return
            state.update(running=True, stop=False, error=None)
        crawl_log.reset(workers=chosen["workers"])  # clear the last run's lines before the page reads again
        threading.Thread(target=run_crawl, args=(chosen, save), daemon=True).start()
        self.send_json({"ok": True})


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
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
