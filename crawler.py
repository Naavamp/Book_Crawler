##Shulamit
import queue
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from urllib.parse import urlparse
import results
from parsers import find_links, read_page
from settings import CrawlSettings, make_fetcher
import crawl_log
from blocklist import is_blocked
from robots import RobotsRules

_worker_context = threading.local()


def _initialize_worker(worker_numbers):
    _worker_context.number = worker_numbers.get()


def visit(url):
    """Runs on a worker thread. Touches nothing shared.
    Returns {"url", "status", "links", "title", "text"}:
    links is a list, title and text are None for a page that did not come back with a status of 200."""
    worker_number = getattr(_worker_context, "number", 1)
    fetcher = make_fetcher(url)
    started = time.time()
    try:
        fetch_result = fetcher.fetch(url)
    except Exception:
        crawl_log.log_fetch(worker_number, url, 500, started)
        raise
    crawl_log.log_fetch(worker_number, url, fetch_result[0], started)

    status = fetch_result[0]
    html = fetch_result[1]
    page = {"url": url, "status": status, "links": [], "title": None, "text": None}
    if status == 200:
        parse_result = read_page(html, url)
        page["title"] = parse_result["title"]
        page["text"] = parse_result["text"]
        page["links"] = find_links(html, url)
    return page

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
    robots = RobotsRules(CrawlSettings().user_agent, make_fetcher)
    frontier = deque([base_url])
    pending = set()
    seen = {base_url}
    parent_of = {base_url: None}   # for the crawl log: the page each url was first found on
    crawl_log.reset(workers=max_num_threads)
    crawl_log.log_start(base_url, max_num_threads, CrawlSettings().max_pages, CrawlSettings().delay)
    if not robots.allowed(base_url):   # even the start page is not allowed
        frontier.clear()
        counts["disallowed"] = counts.get("disallowed", 0) + 1
    worker_numbers = queue.Queue()
    for worker_number in range(1, max_num_threads + 1):
        worker_numbers.put(worker_number)
    with ThreadPoolExecutor(max_workers=max_num_threads,
                            initializer=_initialize_worker,
                            initargs=(worker_numbers,)) as threads:
        while frontier or pending:
            while frontier and len(pending) < max_num_threads:
                current = frontier.popleft()
                pending.add(threads.submit(visit, current))
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            for future in done:
                result = future.result()
                saved = {"page": 1}   # for the crawl log: rows saved for this page
                new_links = 0         # for the crawl log: links added to the frontier
                db.save_page(result["url"], result["status"], result["title"], result["text"])
                if result["status"] == 200:
                    counts["pages"] += 1
                    if result["title"] is not None:
                        db.save_title(result["title"])
                        saved["title"] = 1
                    if result["text"] is not None:
                        db.save_text(result["text"])
                        saved["text"] = 1
                    for link in result["links"]:
                        if urlparse(link).netloc != urlparse(base_url).netloc:  # link is external
                            counts["external"] += 1
                            crawl_log.log_external(link, result["url"])
                        if link not in seen:
                            seen.add(link)
                            if is_blocked(link):  # title not appropriate: never fetch it
                                counts["blocked"] = counts.get("blocked", 0) + 1
                                continue
                            parent_of[link] = result["url"]
                            if urlparse(link).netloc == urlparse(base_url).netloc:  # link is not external
                                if robots.allowed(link):
                                    frontier.append(link)
                                    new_links += 1
                                else:  # robots.txt says no: never fetch it
                                    counts["disallowed"] = counts.get("disallowed", 0) + 1
                            db.save_link(result["url"], link)
                            saved["link"] = saved.get("link", 0) + 1
                else:
                    counts["broken"] += 1
                kind = "text" if result["status"] == 200 else "broken"
                crawl_log.log_page(result["url"], parent_of.get(result["url"]), result["status"], kind,
                                   result["title"], len(result["links"]), new_links, len(frontier),
                                   saved, counts)
    db.commit()
    return counts