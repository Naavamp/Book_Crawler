##Efrat

class CrawlSettings:
    """Read-only settings. Every call gives back the same object (a Singleton, made in __new__).
    Fields: start = "https://books.toscrape.com/index.html", workers = 4,
    delay = 0.2, max_pages = 2000, db_file = "books.db"."""


def make_fetcher(url):
    """Factory: picks the fetcher for a url, so no other part has to.
    A url that starts with "file:" gets a FileFetcher; any other url gets an HttpFetcher.
    Import them inside the function: from fetch import HttpFetcher, FileFetcher"""