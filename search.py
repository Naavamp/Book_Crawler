##Team C
# Contract: docs/CONTRACTS.md. Change what is inside each function, not its name,
# its arguments or what it gives back.


def build_index(db):
    """Builds the index from the pages in the database and saves it. Gives back None.

    STUB: does nothing yet.
    """
    return None


def search(db, query, limit=10):
    """The best pages for the words in query, best first, at most limit of them.
    Each result is {"url", "title", "score", "preview"}.

    STUB: gives back made-up results in the right shape. Team C replaces this
    with a search of the real index.
    """
    if not query.strip():
        return []
    fake = [
        {"url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
         "title": "A Light in the Attic", "score": 2.0,
         "preview": f"...a made-up preview around '{query}'..."},
        {"url": "https://books.toscrape.com/index.html",
         "title": "All products", "score": 1.0,
         "preview": f"...another made-up preview around '{query}'..."},
    ]
    return fake[:limit]


def suggest(db, prefix, limit=10):
    """Page titles that start with prefix, at most limit of them.

    STUB: gives back made-up titles. Team C replaces this with the real titles
    from the database.
    """
    if not prefix.strip():
        return []
    fake = ["A Light in the Attic", "A Made-Up Title"]
    return fake[:limit]
