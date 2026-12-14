##Shulamit
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from collections import deque
from urllib.parse import urlparse

from parsers import find_links, read_page
from settings import CrawlSettings, make_fetcher

def visit(url):
    """Runs on a worker thread. Touches nothing shared.
    Returns {"url", "status", "links", "title", "text"}: links is a list,
    title and text are None for a page that did not come back with 200."""
    status, html = make_fetcher(url).fetch(url)
    page = {"url": url, "status": status, "links": [], "title": None, "text": None}
    if status == 200:
        page["links"] = find_links(html, url)
        page.update(read_page(html, url))
    return page

def crawl(db, counts):
    """Runs on the main thread. Keeps every worker busy (submit + wait(FIRST_COMPLETED)).
    Only this function changes frontier, seen, counts and the database.
    counts has the keys pages, books, external, broken:
      pages    +1 for each page that came back with status 200
      books    not changed: generic crawling does not look for books
      broken   +1 for each page that did not come back with 200
      external +1 for each link to another site (each time it is seen)
    Returns counts."""
    base_url = CrawlSettings().start
    max_num_threads = 10
    frontier = deque([base_url])
    pending = set()
    seen = {base_url}
    with ThreadPoolExecutor(max_workers=max_num_threads) as threads:
        while frontier or pending:
            while frontier and len(pending) < max_num_threads:
                current = frontier.popleft()
                pending.add(threads.submit(visit, current))
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            for future in done:
                result = future.result()
                db.save_page(result["url"], result["status"], result["title"], result["text"])
                if result["status"] == 200:
                    counts["pages"] += 1
                    for link in result["links"]:
                        if urlparse(link).netloc != urlparse(base_url).netloc:  # link is external
                            counts["external"] += 1
                        if link not in seen:
                            seen.add(link)
                            if urlparse(link).netloc == urlparse(base_url).netloc:  # link is not external
                                frontier.append(link)
                            db.save_link(result["url"], link)
                else:
                    counts["broken"] += 1
    db.commit()
    return counts