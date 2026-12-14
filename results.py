#Ariella

def save_totals(db, counts, path="totals.json"):
    """Writes counts plus books_in_db and categories_in_db (from db.count) to a JSON file."""
    totals = dict(counts)               #creates deep copy

    totals["books_in_db"]      = db.count("books")
    totals["categories_in_db"] = db.count("categories")

    with open(path, "w") as file:
        json.dump(totals, file)

def load_totals(path="totals.json"):
    """Reads the JSON back into a dict."""
    with open(path) as file:
        return json.load(file)

def check(totals, books=1000, categories=50):
    """Prints ok, or FAIL: <books> books, <categories> categories (the numbers in the database).
    Returns True or False."""
    b = totals["books_in_db"]
    c = totals["categories_in_db"]

    if b >= books and c >= categories:
        print("ok")
        return True
    else
        print(f"FAIL: {b} books, {c} categories")
        return False