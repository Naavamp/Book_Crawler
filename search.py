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
    """
    if not query or not query.strip():
        return []

    # For now, nonempty search always returns page.
    # Iy"H soon it will differentiate between product searches, book searches, etc.
    # I may also move the SQL code to here instead of search_pages method.
    results = db.search_pages(query, limit)
    if results is None:
        return []
    else:
        return results


def suggest(db, prefix, limit=10):
    """Page titles that start with prefix, at most limit of them.

    STUB: gives back made-up titles. Team C replaces this with the real titles
    from the database.
    """
    if not prefix.strip():
        return []
    fake = ["A Light in the Attic", "A Made-Up Title"]
    return fake[:limit]
