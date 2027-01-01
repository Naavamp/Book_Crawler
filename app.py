##Team A
"""The website: Search, Products and Crawl screens. Run from the repo folder:

    python app.py

Then open http://127.0.0.1:5000 in a browser. Only this computer can open it.

The screens only call contract functions (docs/CONTRACTS.md) and show what comes back:
    Search    search(db, query)           Team C
    Products  find_products(db, low, high) Team B
    Crawl     crawl(db, counts)           Team A, drawn live from the crawl log
There is no searching, sorting or SQL in here.
"""
import json
import math
import os
import threading

from flask import Flask, g, redirect, render_template, request, send_from_directory, url_for
from markupsafe import Markup, escape

import crawl_log
from crawler import crawl
from products import find_products
from search import build_index, search
from settings import CrawlSettings

app = Flask(__name__)


# ---------- the database ----------

def open_db():
    """A new connection to the real database."""
    from general_database import GeneralDB

    return GeneralDB(CrawlSettings().db_file)


def get_db():
    """This page's connection: opened the first time it is needed, closed by close_db()."""
    if "db" not in g:
        g.db = open_db()
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.conn.close()


# ---------- helpers ----------

@app.template_filter("preview")
def safe_preview(text):
    """A search preview that is safe to show. Its words come from other people's websites, so
    any html in them is turned into plain text. Only the <b> around matched words is kept."""
    safe = str(escape(text or ""))
    return Markup(safe.replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>"))


def in_sections(results):
    """search() gives back a list of pages today. Issue #77 changes that to a dict with
    "pages", "products" and "quotes". This accepts both, so the screen works before and after."""
    if isinstance(results, dict):
        return results
    return {"pages": results, "products": [], "quotes": []}


def read_price(text, if_empty):
    """The number typed in a price box, or if_empty when the box is empty.
    Raises ValueError for anything that is not a price."""
    if not text.strip():
        return if_empty
    price = float(text)
    if not math.isfinite(price) or price < 0:
        raise ValueError("not a price")
    return price


# ---------- the screens ----------

@app.route("/")
def search_screen():
    query = request.args.get("q", "").strip()
    results = in_sections(search(get_db(), query)) if query else None
    return render_template("search.html", query=query, results=results)


@app.route("/products")
def products_screen():
    low, high = request.args.get("low", ""), request.args.get("high", "")
    products, problem = None, None
    if low.strip() or high.strip():
        try:
            low_price, high_price = read_price(low, 0), read_price(high, math.inf)
        except ValueError:
            problem = "Type prices as numbers, such as 10 or 24.99."
        else:
            if low_price > high_price:
                problem = "The lowest price is more than the highest price."
            else:
                products = find_products(get_db(), low_price, high_price)
    return render_template("products.html", low=low, high=high, products=products, problem=problem)


# ---------- the Crawl screen ----------

MOST_PAGES = 100   # the biggest crawl the screen can start; use main.py for a full one

# The crawl this website is running or ran last. One at a time: start_lock guards "running".
crawl_state = {"running": False, "limit": 0, "counts": None, "problem": None}
start_lock = threading.Lock()


def run_crawl(limit):
    """Runs on its own thread, so the website keeps answering while the crawl goes on."""
    usual_limit = CrawlSettings.max_pages
    db = None
    try:
        # CrawlSettings() is read-only, so this crawl's limit is set on the class and put back.
        CrawlSettings.max_pages = limit
        db = open_db()
        crawl_state["counts"] = crawl(db, {"pages": 0, "external": 0, "broken": 0})
        build_index(db)   # so the new pages can be searched
    except Exception:
        app.logger.exception("The crawl stopped")
        crawl_state["problem"] = "The crawl stopped because of an error. The terminal says why."
    finally:
        CrawlSettings.max_pages = usual_limit
        if db is not None:
            db.conn.close()
        crawl_state["running"] = False


@app.route("/crawl")
def crawl_screen():
    return render_template("crawl.html", most=MOST_PAGES, problem=request.args.get("problem"))


@app.route("/crawl", methods=["POST"])
def start_crawl():
    try:
        limit = int(request.form.get("limit", ""))
    except ValueError:
        limit = 0
    if not 1 <= limit <= MOST_PAGES:
        return redirect(url_for("crawl_screen", problem="limit"))

    with start_lock:
        if crawl_state["running"]:
            return redirect(url_for("crawl_screen", problem="busy"))
        crawl_state.update(running=True, limit=limit, counts=None, problem=None)
    crawl_log.reset()   # empty the last crawl's log now, so the screen does not show it
    threading.Thread(target=run_crawl, args=(limit,), daemon=True).start()
    return redirect(url_for("crawl_screen"))


@app.route("/crawl/log")
def crawl_progress():
    """The crawl's state and its log so far. The Crawl screen asks for this every second."""
    state = dict(crawl_state)   # read before the log, so "finished" never hides the last lines
    lines = []
    if os.path.exists(crawl_log.LOG_FILE):
        with open(crawl_log.LOG_FILE, encoding="utf-8") as f:
            # A line without its newline is still being written: leave it for the next time.
            lines = [json.loads(line) for line in f if line.endswith("\n")]
    return dict(state, lines=lines)


@app.route("/crawl/graph")
def crawl_graph():
    return send_from_directory(app.root_path, "crawler_graph.html")


@app.errorhandler(500)
def something_went_wrong(error):
    """Shown when a page crashes. The details are printed in the terminal, not on the page."""
    return render_template("error.html"), 500


if __name__ == "__main__":
    app.run()   # 127.0.0.1 only: other computers cannot open it