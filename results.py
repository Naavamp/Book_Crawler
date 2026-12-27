import json

#Ariella

# After the crawl, save the totals to totals.json, read them back,
# and check that the database contains enough saved pages.
# Previous crawls may have already saved additional pages.


def save_totals(db, counts, path="totals.json"):
    """Writes crawl counts and database totals to a JSON file."""

    totals = dict(counts)
    totals["pages_in_db"] = db.count("pages")
    totals["links_in_db"] = db.count("links")

    with open(path, "w", encoding="utf-8") as f:
        json.dump(totals, f, indent=2)


def load_totals(path="totals.json"):
    """Reads the JSON back into a dict."""

    with open(path, encoding="utf-8") as f:
        return json.load(f)


def check(totals, books=1000, categories=50):
    """Checks that the database contains at least as many pages
    as were visited during the current crawl.
    Returns True or False.
    """

    expected = totals["pages"] + totals["broken"]
    pages_in_db = totals["pages_in_db"]

    # Previous crawls may have saved additional pages.
    if pages_in_db >= expected:
        print("ok")
        return True

    print(f"FAIL: {pages_in_db} pages in the database, expected {expected}")
    return False
