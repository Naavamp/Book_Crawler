##Owner: ____
##handle breaking it down into diff threads and workers
## multiple processors
import requests
import time

from settings import CrawlSettings

from urllib.parse import urlparse
from urllib.request import url2pathname
import os


# What you're doing: given a url, get the page and give back (status, html).
#   HttpFetcher gets it from the internet; FileFetcher reads a saved copy from disk.
# One way to do it:
#   1. Write FileFetcher first (no network, easier to test).
#   2. Write HttpFetcher: wait, get the page, check the status, give back the html.
#   3. Add the try/except for a site that doesn't answer.
#
# You're finished when:
#   [ ] python -m unittest tests/test_part2_fetch.py -v  shows OK (1 skipped is fine)
#   [ ] Optional, real site: set LIVE=1 and run it again; test_real_site passes
#   [ ] Your name is on the first line of this file
#   [ ] Your branch part-2-fetch has a pull request, reviewed by someone with another part
#
# Test this part:  python -m unittest tests/test_part2_fetch.py -v


class HttpFetcher:
    def fetch(self, url):
        """Returns (status, html). html is None when there is no page.
        Wait CrawlSettings().delay seconds first. No answer at all: (0, None).
        Set response.encoding = "utf-8" before response.text, or "£" comes out as "Â£".
        Steps (look up each one):
        1. At the top of the file: import time, import requests,
           and from settings import CrawlSettings.
           (Use "import requests", not "from requests import get" - the tests depend on it.)
        2. time.sleep(seconds): wait CrawlSettings().delay seconds.
        3. requests.get(url, timeout=10): gets the page and gives back a response.
        4. response.status_code: the number (200, 404, ...).
        5. Set response.encoding = "utf-8", then read response.text for the html.
        6. If the status is not 200, give back (status, None).
        7. try / except requests.RequestException: when the site doesn't answer
           at all, give back (0, None) instead of crashing.
        """
        time.sleep(CrawlSettings().delay)
        urls = [url]
        parsed_url = urlparse(url)
        if parsed_url.scheme == "http":
            urls.append(parsed_url._replace(scheme="https").geturl())
        elif parsed_url.scheme == "https":
            urls.append(parsed_url._replace(scheme="http").geturl())

        last_status = 0
        last_error = None
        for candidate in urls:
            try:
                page = requests.get(candidate, timeout=10)
            except requests.RequestException as error:
                last_error = error
                continue

            last_status = page.status_code
            if last_status == 200:
                page.encoding = "utf-8"
                return last_status, page.text

        if last_error is not None and last_status == 0:
            print(f"Unable to get page: {last_error}")
        return last_status, None


class FileFetcher:
    """Reads a saved page from disk, for testing without the network."""
    def fetch(self, url):
        """
         Returns (200, html) for a file that exists, (404, None) for one that does not.

        Steps (look up each one):
        1. A file url looks like file:///C:/pages/index.html. Turn it into a path:
           from urllib.parse import urlparse
           from urllib.request import url2pathname
           path = url2pathname(urlparse(url).path)
        2. os.path.exists(path) (import os), or pathlib.Path(path).exists().
        3. open(path, encoding="utf-8") and .read() the whole file.
        4. Give back (200, html), or (404, None) if the file isn't there.
        """
        try:
            path = url2pathname(urlparse(url).path)
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    html = f.read()
                    return 200, html
            else:
                return 404, None
        except:
            return 404, None
       
