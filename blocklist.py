"""Keeps the crawler away from book pages whose titles are not appropriate for class.

books.toscrape.com puts the book's title in its URL, e.g.
http://books.toscrape.com/catalogue/the-sex-lives-of-cannibals_123/index.html,
so a page can be skipped before it is ever fetched."""
import re
from urllib.parse import urlparse

BLOCKED_WORDS = {
    "sex", "sexy", "sexual", "erotic", "erotica", "porn", "nude", "naked",
    "fetish", "kink", "kinky", "orgasm", "lust", "seduce", "seduction",
    "playboy", "stripper", "hooker", "prostitute",
}


def is_blocked(url):
    """True when a word in the url's path (split on - _ / .) is in BLOCKED_WORDS."""
    words = re.split(r"[-_/.]+", urlparse(url).path.lower())
    return any(word in BLOCKED_WORDS for word in words)
