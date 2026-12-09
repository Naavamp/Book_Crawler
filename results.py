#Ariella

def save_totals(db, counts, path="totals.json"):
    """Writes counts plus books_in_db and categories_in_db (from db.count) to a JSON file."""


def load_totals(path="totals.json"):
    """Reads the JSON back into a dict."""


def check(totals, books=1000, categories=50):
    """Prints ok, or FAIL: <books> books, <categories> categories (the numbers in the database).
    Returns True or False."""