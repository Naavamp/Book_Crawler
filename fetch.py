##handle breaking it down into diff threads and workers
## multiple processors
import requests
from bs4 import BeautifulSoup
import time

from settings import CrawlSettings


class HttpFetcher:
    def fetch(self, url):
        """Returns (status, html). html is None when there is no page.
        Wait CrawlSettings().delay seconds first. No answer at all: (0, None).
        Set response.encoding = "utf-8" before response.text, or "£" comes out as "Â£"."""
        try:
            time.sleep(CrawlSettings().delay)
            page = requests.get(url)
        except:
            print("Unable to get page")
            return 0, None
        status = page.status_code
        page.encoding ="utf-8"
        html = page.text
        return status, html


class FileFetcher:
    """Reads a saved page from disk, for testing without the network."""
    def fetch(self, url):
        """Returns (200, html) for a file that exists, (404, None) for one that does not."""
        try:
            with open(url, encoding="utf-8") as f:
                html = f.read()
                return 200, html
        except:
            return 404, None
