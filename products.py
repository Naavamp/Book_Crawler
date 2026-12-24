##Team B
# Contract: docs/CONTRACTS.md. Change what is inside each function, not its name,
# its arguments or what it gives back.

FAKE_PRODUCTS = [
    {"url": "https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html",
     "name": "Tipping the Velvet", "price": 53.74, "in_stock": True, "category": "Historical Fiction"},
    {"url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
     "name": "A Light in the Attic", "price": 51.77, "in_stock": True, "category": "Poetry"},
    {"url": "https://books.toscrape.com/catalogue/soumission_998/index.html",
     "name": "Soumission", "price": 50.10, "in_stock": False, "category": "Fiction"},
]


class ProductExtractor:
    """STUB. kind is "product"; extract() gives back a product dict."""
    kind = "product"

    def __init__(self, html, url):
        self.html, self.url = html, url

    def extract(self):
        return dict(FAKE_PRODUCTS[0], url=self.url)


class TextExtractor:
    """STUB. kind is "text"; extract() gives back {"title", "text"}."""
    kind = "text"

    def __init__(self, html, url):
        self.html, self.url = html, url

    def extract(self):
        return {"title": "A made-up title", "text": "Made-up text for this page."}


class QuoteExtractor:
    """STUB for the second page type. kind is "quote"; extract() gives back
    {"url", "text", "author", "tags"}. Team B may build "job" or "article"
    instead (see docs/CONTRACTS.md)."""
    kind = "quote"

    def __init__(self, html, url):
        self.html, self.url = html, url

    def extract(self):
        return {"url": self.url, "text": "A made-up quote.",
                "author": "A made-up author", "tags": ["made-up"]}


def make_extractor(html, url):
    """Factory: the right extractor for this page.

    STUB: calls a page a quote page when it is on quotes.toscrape.com, and a
    product page when its url has "catalogue/" and does not have "category/".
    Team B replaces this with real checks of the html (schema.org first).
    """
    if "quotes.toscrape.com" in url:
        return QuoteExtractor(html, url)
    if "catalogue/" in url and "category/" not in url:
        return ProductExtractor(html, url)
    return TextExtractor(html, url)


def read_product(html, url):
    """A product dict, or None if this is not a product page."""
    extractor = make_extractor(html, url)
    if extractor.kind != "product":
        return None
    return extractor.extract()


def find_products(db, low, high):
    """The products priced from low to high (both included), cheapest first.

    Products are sorted by price before binary search because get_products()
    does not guarantee their order.
    """
    products = sorted(db.get_products(), key=lambda product: product["price"])
    start = binary_search_left(products, low)
    end = binary_search_right(products, high)
    return products[start:end]

def binary_search_left(items, target):
    lo, hi = 0, len(items)
    while lo < hi:
        mid = (lo + hi) // 2
        if items[mid]["price"] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo

def binary_search_right(items, target):
    lo, hi = 0, len(items)
    while lo < hi:
        mid = (lo + hi) // 2
        if items[mid]["price"] <= target:
            lo = mid + 1
        else:
            hi = mid
    return lo

