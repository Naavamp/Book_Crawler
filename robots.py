"""robots.txt rules for the crawler (Team A, task A2).

A site's robots.txt says which pages crawlers may visit. RobotsRules reads it once per site
and answers allowed(url) before the crawler puts a page on its queue.

robots.txt is fetched through the same fetcher factory as every other page, so tests that
swap in a fake fetcher never touch the network.

What each answer for robots.txt means (the usual rule, also used by Python's robotparser):
    200                 follow the rules in the file
    401 or 403          the site keeps crawlers out: nothing is allowed
    anything else       no rules (404, no answer, a file: url): everything is allowed
"""
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser


class RobotsRules:
    def __init__(self, user_agent, make_fetcher):
        """user_agent   -- the name the crawler uses; robots.txt rules can name it
        make_fetcher -- the factory that gives a fetcher for a url (settings.make_fetcher)"""
        self.user_agent = user_agent
        self.make_fetcher = make_fetcher
        self._sites = {}   # "http://host" -> RobotFileParser, read once per site

    def allowed(self, url):
        """True if robots.txt lets the crawler fetch this url."""
        parts = urlparse(url)
        if parts.scheme not in ("http", "https"):
            return True                    # file: pages in tests have no robots.txt
        site = f"{parts.scheme}://{parts.netloc}"
        if site not in self._sites:
            self._sites[site] = self._read(site)
        return self._sites[site].can_fetch(self.user_agent, url)

    def _read(self, site):
        """Fetch and parse site/robots.txt. Never raises: a problem means no rules."""
        rules = RobotFileParser(site + "/robots.txt")
        try:
            status, text = self.make_fetcher(site + "/robots.txt").fetch(site + "/robots.txt")
        except Exception:
            status, text = 0, None
        if status == 200 and text is not None:
            rules.parse(text.splitlines())
        elif status in (401, 403):
            rules.disallow_all = True
        else:
            rules.allow_all = True
        return rules
