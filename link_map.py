##Team A
# Contract: docs/CONTRACTS.md. Change what is inside the function, not its name,
# its arguments or what it gives back.


def top_linked(db, n):
    """The n pages most linked to, as a list of (url, link_count), most linked first.

    STUB: gives back made-up data in the right shape. Team A replaces this with
    real code that counts the rows in the links table.
    """
    fake = [
        ("https://books.toscrape.com/index.html", 120),
        ("https://books.toscrape.com/catalogue/category/books/poetry_23/index.html", 40),
        ("https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html", 3),
    ]
    return fake[:n]
