def visit(url):
    """Runs on a worker thread. Touches nothing shared.
    Returns {"url", "status", "links", "book"}: links is a list, book is a dict or None."""


def crawl(db, counts):
    """Runs on the main thread. Keeps every worker busy (submit + wait(FIRST_COMPLETED)).
    Only this function changes frontier, seen, counts and the database.
    counts has the keys pages, books, external, broken:
      pages    +1 for each page that came back with status 200
      books    +1 for each of those pages that was a book page
      broken   +1 for each page that did not come back with 200
      external +1 for each link to another site (each time it is seen)
    Returns counts."""