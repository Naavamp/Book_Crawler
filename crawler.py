##Shulamit
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from collections import deque
from urllib.parse import urlparse

import results
from fetch import HttpFetcher
from parsers import read_page, find_links
from settings import CrawlSettings

fetcher = HttpFetcher

def visit(url):
    """Runs on a worker thread. Touches nothing shared.
    Returns {"url", "status", "links", "title", "text"}: links is a list, book is a dict or None."""
    fetch_result = fetcher.fetch(url)
    status = fetch_result[0]
    html = fetch_result[1]
    links = []
    title = None
    text = None
    if status == 200:
        parse_result = read_page(html, url)
        title = parse_result["title"]
        text = parse_result["text"]
        links = find_links(html, url)
    return {"url": url, "status": status, "links": links, "title": title, "text": text}

def crawl(db, counts):
    """Runs on the main thread. Keeps every worker busy (submit + wait(FIRST_COMPLETED)).
    Only this function changes frontier, seen, counts and the database.
    counts has the keys pages, books, external, broken:
      pages    +1 for each page that came back with status 200
      broken   +1 for each page that did not come back with 200
      external +1 for each link to another site (each time it is seen)
    Returns counts."""
    base_url = CrawlSettings().start
    max_num_threads = CrawlSettings().workers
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
                db.save_page(result["url"], result["status"])
                if result["status"] == 200:
                    counts["pages"] += 1
                    if result["title"] is not None:
                        db.save_title(result["title"])
                    if results["text"] is not None:
                        db.save_text(results["text"])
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