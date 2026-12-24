##Owner: ____
##handle breaking it down into diff threads and workers
## multiple processors

import requests
import time
import os

from settings import CrawlSettings
from urllib.parse import urlparse
from urllib.request import url2pathname
from urllib.robotparser import RobotFileParser
from blocklist import is_approved, is_blocked


class HttpFetcher:
    robots_cache = {}

    def is_allowed(self, url):
        if not is_approved(url) or is_blocked(url):
            return False

        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        robots_url = base_url + "/robots.txt"
        user_agent = CrawlSettings().user_agent

        if base_url in self.robots_cache:
            return self.robots_cache[base_url].can_fetch(user_agent, url)

        try:
            time.sleep(CrawlSettings().delay)
            response = requests.get(
                robots_url,
                headers={"User-Agent": user_agent},
                timeout=10,
                allow_redirects=False
            )
        except requests.RequestException:
            return False

        parser = RobotFileParser()

        if response.status_code == 200:
            parser.parse(response.text.splitlines())
        elif response.status_code == 404:
            parser.parse(["User-agent: *", "Disallow:"])
        else:
            return False

        self.robots_cache[base_url] = parser
        return parser.can_fetch(user_agent, url)

    def fetch(self, url):
        """Returns (status, html).
        Checks robots.txt before requesting a page.
        Waits before making a request and sends the class user agent.
        Returns (0, None) if the website does not respond.
        """

        if not self.is_allowed(url):
            return 403, None

        time.sleep(CrawlSettings().delay)
        urls = [url]

        last_status = 0
        last_error = None

        for candidate in urls:
            try:
                page = requests.get(
                    candidate,
                    headers={"User-Agent": CrawlSettings().user_agent},
                    timeout=10,
                    allow_redirects=False
                )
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
        """Returns (200, html) for an existing file,
        or (404, None) if the file does not exist.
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