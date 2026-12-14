##Shulamit
import queue
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from collections import deque
from parsers import find_links, read_book
from settings import CrawlSettings, make_fetcher

_worker_context = threading.local()


def _initialize_worker(worker_numbers):
    _worker_context.number = worker_numbers.get()


def visit(url):
    """Runs on a worker thread. Touches nothing shared.
    Returns {"url", "status", "links", "book"}: links is a list, book is a dict or None."""
    import crawl_log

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
    links = []
    book = None
    if status == 200:
        links = find_links(html, url)
        book = read_book(html, url)
    return {"url": url, "status": status, "links": links, "book": book}

def crawl(db, counts):
    """Runs on the main thread. Keeps every worker busy (submit + wait(FIRST_COMPLETED)).
    Only this function changes frontier, seen, counts and the database.
    counts has the keys pages, books, external, broken:
      pages    +1 for each page that came back with status 200
      books    +1 for each of those pages that was a book page
      broken   +1 for each page that did not come back with 200
      external +1 for each link to another site (each time it is seen)
    Returns counts."""
    base_url = "https://books.toscrape.com"
    import crawl_log

    settings = CrawlSettings()
    max_num_threads = settings.workers
    frontier = deque([base_url])
    pending = set()
    seen = {base_url}
    crawl_log.reset(workers=max_num_threads)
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
                db.save_page(result["url"], result["status"])
                if result["status"] == 200:
                    counts["pages"] += 1
                    if result["book"] is not None:
                        db.save_book(result["book"])
                        counts["books"] += 1
                    for link in result["links"]:
                        if not link.startswith(base_url):  # link is external
                            counts["external"] += 1
                        if link not in seen:
                            seen.add(link)
                            if link.startswith(base_url):  # link is not external
                                frontier.append(link)
                            db.save_link(result["url"], link)
                else:
                    counts["broken"] += 1
    return counts