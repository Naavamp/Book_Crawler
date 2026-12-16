"""Watch the class crawler while it runs, and compare different numbers of worker threads.

Run it from the repo folder:
    python live_view.py
Then open http://localhost:8000/crawl-live.html (it opens by itself if it can).

Pick a site, a number of workers and a page limit, then press Start.
It runs the real crawler (crawler.py, fetch.py, parsers.py) with that many workers,
and the page shows each page as a worker finishes it.
It does not save anything to the database, so it works before the database part is done.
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
SITES = {
    "books": "https://books.toscrape.com/index.html",
    "quotes": "https://quotes.toscrape.com/",
}
WORKER_CHOICES = [1, 2, 4, 8, 20]
LIMIT_CHOICES = [50, 100, 200]

state = {"running": False, "stop": False, "error": None}
state_lock = threading.Lock()


class NoDatabase:
    """Stands in for the database. Every save does nothing."""
    def save_page(self, *args): pass
    def save_link(self, *args): pass
    def save_title(self, *args): pass
    def save_text(self, *args): pass
    def commit(self): pass


def run_crawl(site, workers, limit):
    """Runs the class crawler on a background thread, stopping after `limit` pages."""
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

    CrawlSettings.start = SITES[site]
    CrawlSettings.workers = workers
    crawler.visit = visit_with_limit
    try:
        crawler.crawl(NoDatabase(), {"pages": 0, "external": 0, "broken": 0})
    except Exception as e:
        state["error"] = f"{type(e).__name__}: {e}"
    finally:
        crawler.visit = real_visit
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
                            "events": read_log(), "sites": list(SITES),
                            "workers": WORKER_CHOICES, "limits": LIMIT_CHOICES})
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
        site = query.get("site", ["books"])[0]
        try:
            workers = int(query.get("workers", ["4"])[0])
            limit = int(query.get("limit", ["100"])[0])
        except ValueError:
            workers, limit = 0, 0
        if site not in SITES or workers not in WORKER_CHOICES or limit not in LIMIT_CHOICES:
            self.send_json({"error": "pick a site, workers and page limit from the lists"}, 400)
            return
        with state_lock:
            if state["running"]:
                self.send_json({"error": "a crawl is already running"}, 409)
                return
            state.update(running=True, stop=False, error=None)
        crawl_log.reset(workers=workers)  # clear the last run's lines before the page reads again
        threading.Thread(target=run_crawl, args=(site, workers, limit), daemon=True).start()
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
