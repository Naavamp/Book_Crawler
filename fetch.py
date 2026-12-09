##SHulamit

##handle breaking it down into diff threads and workers
## multiple processors

class HttpFetcher:
    def fetch(self, url):
        """Returns (status, html). html is None when there is no page.
        Wait CrawlSettings().delay seconds first. No answer at all: (0, None).
        Set response.encoding = "utf-8" before response.text, or "£" comes out as "Â£"."""


class FileFetcher:
    """Reads a saved page from disk, for testing without the network."""
    def fetch(self, url):
        """Returns (200, html) for a file that exists, (404, None) for one that does not."""

