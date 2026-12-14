#Ariella

# What you're doing: after the crawl, save the totals to totals.json, read them back,
#   and check that the database has 1,000 books and 50 categories.
# One way to do it:
#   1. save_totals and load_totals (json.dump / json.load).
#   2. check: compare, print, give back True or False.
#
# You're finished when:
#   [ ] python -m unittest tests/test_part6_results.py -v  shows OK
#   [ ] Your branch part-6-results has a pull request, reviewed by someone with another part
#
# Test this part:  python -m unittest tests/test_part6_results.py -v


def save_totals(db, counts, path="totals.json"):
    """Writes counts plus books_in_db and categories_in_db (from db.count) to a JSON file. 

    Steps (look up each one):
    1. import json at the top of the file.
    2. Make a new dict with everything in counts (dict(counts) copies it),
       then add "books_in_db": db.count("books") and "categories_in_db": db.count("categories").
    3. with open(path, "w", encoding="utf-8") as f:  json.dump(totals, f, indent=2)
    """
    
    totals = dict(counts)               #creates deep copy
    
    totals["books_in_db"]      = db.count("books")
    totals["categories_in_db"] = db.count("categories")

    with open(path, "w") as file:
        json.dump(totals, file)

def load_totals(path="totals.json"):
    """Reads the JSON back into a dict."""
    with open(path, encoding="utf-8") as file:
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


def check(totals, books=1000, categories=50):
    """Prints ok, or FAIL: <books> books, <categories> categories (the numbers in the database).
    Returns True or False.

    Steps:
    1. Compare totals["books_in_db"] with books and totals["categories_in_db"] with categories.
    2. Both match: print("ok") and return True.
    3. Otherwise print it exactly like this, with the numbers from totals:
       FAIL: 20 books, 1 categories
       (an f-string), and return False.
    """
