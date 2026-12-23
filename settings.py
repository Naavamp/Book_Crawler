##Efrat
from dotenv import load_dotenv
import os

load_dotenv()

class CrawlSettings:
    """Read-only settings. Every call gives back the same object (a Singleton, made in __new__).
        Fields: start = "http://books.toscrape.com/index.html", workers = 4,
        delay = 0.2, max_pages = 2000, db_file = DATABASE_URL from the environment."""

    start = "http://books.toscrape.com/index.html"
    workers = 4
    delay = 0.2
    max_pages = 2000
    db_file = os.getenv("DATABASE_URL")
    user_agent = "BookCrawlerClassProject/1.0 (school project)"

    _instance = None

    def __new__(settings): #cls is the python convention for 'the class itself'
        if settings._instance is None:
            settings._instance = super().__new__(settings)
        return settings._instance

    def __setattr__(self, name, value):
        raise AttributeError("CrawlSettings is read-only")

def make_fetcher(url):
    """Factory: picks the fetcher for a url, so no other part has to.
    A url that starts with "file:" gets a FileFetcher; any other url gets an HttpFetcher.
    Import them inside the function: from fetch import HttpFetcher, FileFetcher"""

    from fetch import HttpFetcher, FileFetcher

    if url.startswith("file:"):
        return FileFetcher()
    return HttpFetcher()