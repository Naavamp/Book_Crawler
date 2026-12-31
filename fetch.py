##Owner: ____
##handle breaking it down into diff threads and workers
## multiple processors

import requests
import time
import os
import threading

from settings import CrawlSettings
from urllib.parse import urlparse
from urllib.request import url2pathname
from urllib.robotparser import RobotFileParser
from blocklist import is_approved, is_blocked


class HttpFetcher:
    robots_cache = {}
    site_locks = {}
    locks_guard = threading.Lock()
    stopped_sites = set()

    def get_site_lock(self, url):
        hostname = urlparse(url).hostname

        with self.locks_guard:
            if hostname not in self.site_locks:
                self.site_locks[hostname] = threading.RLock()

            return self.site_locks[hostname]

    def _request(self, url, delay=None, robots=False):
        """Internal request method used for approved pages and robots.txt."""

        if not is_approved(url) or is_blocked(url):
            raise requests.RequestException("Blocked URL")

        parsed = urlparse(url)
        hostname = parsed.hostname

        if robots:
            request_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        else:
            request_url = url

        # Always wait at least one second between requests.
        delay = max(1.0, CrawlSettings().delay, delay or 0)

        with self.get_site_lock(url):
            if hostname in self.stopped_sites:
                raise requests.RequestException("Website paused")

            time.sleep(delay)

            response = requests.get(
                request_url,
                headers={"User-Agent": CrawlSettings().user_agent},
                timeout=10,
                allow_redirects=False
            )

            # Stop requesting pages when the website asks us to slow down.
            headers = getattr(response, "headers", {})

            if (
                    response.status_code in (429, 503)
                    or headers.get("Retry-After") is not None
            ):
                self.stopped_sites.add(hostname)

            return response

    def request_page(self, url, delay=None):
        """Checks website restrictions before requesting a page."""

        if not is_approved(url) or is_blocked(url):
            raise requests.RequestException("Blocked URL")

        with self.get_site_lock(url):
            if not self.is_allowed(url):
                raise requests.RequestException("Blocked by robots.txt")

            parsed = urlparse(url)
            base_url = f"{parsed.scheme}://{parsed.netloc}"
            parser = self.robots_cache[base_url]
            user_agent = CrawlSettings().user_agent

            delay = max(1.0, CrawlSettings().delay, delay or 0)

            crawl_delay = parser.crawl_delay(user_agent)

            if crawl_delay is not None:
                delay = max(delay, crawl_delay)

            rate = parser.request_rate(user_agent)

            if rate is not None and rate.requests > 0:
                delay = max(
                    delay,
                    rate.seconds / rate.requests
                )

            return self._request(url, delay)

    def is_allowed(self, url):
        if not is_approved(url) or is_blocked(url):
            return False

        parsed = urlparse(url)
        hostname = parsed.hostname
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        user_agent = CrawlSettings().user_agent

        with self.get_site_lock(url):

            if hostname in self.stopped_sites:
                return False

            if base_url in self.robots_cache:
                parser = self.robots_cache[base_url]

                if parser is None:
                    return False

                return parser.can_fetch(user_agent, url)

            try:
                response = self._request(url, robots=True)

            except requests.RequestException:
                self.robots_cache[base_url] = None
                return False

            if hostname in self.stopped_sites:
                self.robots_cache[base_url] = None
                return False

            parser = RobotFileParser()

            if response.status_code == 200:
                lines = response.text.splitlines()

                # Be conservative with robots rules that Python's
                # built-in parser may not interpret correctly.
                for line in lines:
                    rule = line.split("#", 1)[0].strip()
                    name, separator, value = rule.partition(":")
                    name = name.strip().lower()
                    value = value.strip()

                    if name in ("allow", "disallow"):
                        if "*" in value or "$" in value:
                            self.robots_cache[base_url] = None
                            return False

                    if name == "crawl-delay":
                        if not value.isdigit():
                            self.robots_cache[base_url] = None
                            return False

                parser.parse(lines)

            elif response.status_code == 404:
                parser.parse(["User-agent: *", "Disallow:"])

            else:
                self.robots_cache[base_url] = None
                return False

            self.robots_cache[base_url] = parser

            return parser.can_fetch(user_agent, url)

    def fetch(self, url):
        """Returns (status, html) after checking crawling rules."""

        if not is_approved(url) or is_blocked(url):
            return 403, None

        with self.get_site_lock(url):

            if not self.is_allowed(url):
                return 403, None

            try:
                page = self.request_page(url)

            except requests.RequestException as error:
                print(f"Unable to get page: {error}")
                return 0, None

            if page.status_code == 200:
                page.encoding = "utf-8"
                return 200, page.text

            return page.status_code, None


class FileFetcher:
    """Reads saved pages from disk for offline testing."""

    def fetch(self, url):
        try:
            path = url2pathname(urlparse(url).path)

            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    return 200, f.read()

            return 404, None

        except (OSError, ValueError):
            return 404, None