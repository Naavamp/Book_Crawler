##Team A
"""The website: a Search screen and a Products screen. Run from the repo folder:

    python app.py

Then open http://127.0.0.1:5000 in a browser. Only this computer can open it.

The screens only call contract functions (docs/CONTRACTS.md) and show what comes back:
    Search    search(db, query)           Team C
    Products  find_products(db, low, high) Team B
There is no searching, sorting or SQL in here.
"""
import math

from flask import Flask, g, render_template, request
from markupsafe import Markup, escape

from products import find_products
from search import search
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


@app.errorhandler(500)
def something_went_wrong(error):
    """Shown when a page crashes. The details are printed in the terminal, not on the page."""
    return render_template("error.html"), 500


if __name__ == "__main__":
    app.run()   # 127.0.0.1 only: other computers cannot open it