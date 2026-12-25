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
        path = unquote(urlparse(url).path).lower()
        words = re.split(r"[-_/.]+", path)
        return any(word in BLOCKED_WORDS for word in words)

    except ValueError:
        return True


def is_approved(url):
    """Checks whether a URL is safe and approved for crawling."""

    try:
        parsed = urlparse(url)
        path = unquote(parsed.path)

        if parsed.scheme not in ("http", "https"):
            return False

        if parsed.hostname not in CrawlSettings().approved_hosts:
            return False

        if parsed.username is not None or parsed.password is not None:
            return False

        expected_port = 443 if parsed.scheme == "https" else 80

        if parsed.port not in (None, expected_port):
            return False

        if "." in path.split("/") or ".." in path.split("/"):
            return False

        if "\\" in path or "%" in path:
            return False

        if any(ord(char) < 32 or ord(char) == 127 for char in url + path):
            return False

        if parsed.hostname == "en.wikipedia.org":
            if not path.startswith("/wiki/"):
                return False

            if path == "/wiki/":
                return False

            if ":" in path:
                return False

            if parsed.query:
                return False

        if parsed.hostname == "webscraper.io":
            allowed_path = "/test-sites/e-commerce/static"

            if path != allowed_path and not path.startswith(allowed_path + "/"):
                return False

        if parsed.hostname == "realpython.github.io":
            if not path.startswith("/fake-jobs/"):
                return False

        return True

    except ValueError:
        return False