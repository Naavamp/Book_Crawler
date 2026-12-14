##Shulamit
# What you're doing: run the crawl. Workers fetch and read pages (visit); the main thread
#   keeps the frontier, the seen set, the counts and the database (crawl).
# You're finished when:
#   [ ] python -m unittest tests/test_part4_crawler.py -v  shows OK
#       (it uses a fake site, so it doesn't wait for the other parts)
#   [ ] Every "Still to fix" item in crawl's docstring is done
#   [ ] With parts 2, 3, 5 and 6 merged, python main.py runs to the end on the projector
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from collections import deque
from fetch import HttpFetcher
from parsers import find_links, read_book

fetcher = HttpFetcher

def visit(url):
    """Runs on a worker thread. Touches nothing shared.
    Returns {"url", "status", "links", "book"}: links is a list, book is a dict or None."""
    fetch_result = fetcher.fetch(url)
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
    Returns counts.

    Test this part:  python -m unittest tests/test_part4_crawler.py -v
    (The test uses a fake site, so it works before parts 2, 3 and 5 are done.)

    Still to fix (read through, not run yet):
    1. fetcher = HttpFetcher stores the class, not an object, so fetcher.fetch(url)
       fails. In visit, get the fetcher from the factory:
       from settings import make_fetcher, CrawlSettings  then  make_fetcher(url).fetch(url)
    2. Start from CrawlSettings().start, not a url typed into the code.
    3. Use CrawlSettings().workers (4) threads, not 10.
    4. Stop sending new pages once CrawlSettings().max_pages pages have been sent.
    5. Call db.commit() at the end, or nothing is saved.
    6. save_link is only called for links not seen before. Decide if the links table
       should hold every link, and write the answer in the README."""
    base_url = "https://books.toscrape.com"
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