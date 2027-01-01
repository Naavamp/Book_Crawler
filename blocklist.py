"""Blocks inappropriate titles and unapproved websites."""

import re
from urllib.parse import urlparse, unquote
from settings import CrawlSettings


BLOCKED_WORDS = {
    "sex", "sexy", "sexual", "erotic", "erotica", "porn", "nude", "naked",
    "fetish", "kink", "kinky", "orgasm", "lust", "seduce", "seduction",
    "playboy", "stripper", "hooker", "prostitute",
}


def is_blocked(url):
    """Checks for inappropriate words in the URL path."""
    try:
        # Decode the URL and convert it to lowercase before checking words.
        path = unquote(urlparse(url).path).lower()

        # Split the path into individual words to avoid partial word matches.
        words = re.split(r"[-_/.]+", path)
        return any(word in BLOCKED_WORDS for word in words)

    except ValueError:
        # Do not crawl an invalid URL.
        return True


def is_approved(url):
    """Checks whether a URL is safe and approved for crawling."""

    try:
        parsed = urlparse(url)
        path = unquote(parsed.path)

        # Only allow web URLs from the professor's approved websites.
        if parsed.scheme not in ("http", "https"):
            return False

        if parsed.hostname not in CrawlSettings().approved_hosts:
            return False

        # Reject URLs containing login credentials.
        if parsed.username is not None or parsed.password is not None:
            return False

        # Only allow the standard port for HTTP or HTTPS.
        expected_port = 443 if parsed.scheme == "https" else 80

        if parsed.port not in (None, expected_port):
            return False

        # Prevent URLs from navigating outside their approved path.
        if "." in path.split("/") or ".." in path.split("/"):
            return False

        # Reject backslashes and remaining percent-encoded characters.
        if "\\" in path or "%" in path:
            return False

        # Reject control characters that could make a URL invalid.
        if any(ord(char) < 32 or ord(char) == 127 for char in url + path):
            return False

        # Wikipedia is restricted to regular article pages.
        if parsed.hostname == "en.wikipedia.org":
            if not path.startswith("/wiki/"):
                return False

            if path == "/wiki/":
                return False

            # Skip special pages, namespaces, edit and history requests.
            if ":" in path:
                return False

            if parsed.query:
                return False

        # Only the static e-commerce test pages are approved.
        if parsed.hostname == "webscraper.io":
            allowed_path = "/test-sites/e-commerce/static"

            if path != allowed_path and not path.startswith(allowed_path + "/"):
                return False

        # Only the fake jobs section of Real Python is approved.
        if parsed.hostname == "realpython.github.io":
            if not path.startswith("/fake-jobs/"):
                return False

        return True

    except ValueError:
        # Reject malformed URLs instead of stopping the crawler.
        return False
