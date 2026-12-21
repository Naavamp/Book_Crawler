# Book_Crawler

[![part 1 settings](https://github.com/Naavamp/Book_Crawler/actions/workflows/part1.yml/badge.svg?branch=main)](https://github.com/Naavamp/Book_Crawler/actions/workflows/part1.yml) [![part 2 fetch](https://github.com/Naavamp/Book_Crawler/actions/workflows/part2.yml/badge.svg?branch=main)](https://github.com/Naavamp/Book_Crawler/actions/workflows/part2.yml) [![part 3 parsers](https://github.com/Naavamp/Book_Crawler/actions/workflows/part3.yml/badge.svg?branch=main)](https://github.com/Naavamp/Book_Crawler/actions/workflows/part3.yml) [![part 4 crawler](https://github.com/Naavamp/Book_Crawler/actions/workflows/part4.yml/badge.svg?branch=main)](https://github.com/Naavamp/Book_Crawler/actions/workflows/part4.yml) [![part 5 database](https://github.com/Naavamp/Book_Crawler/actions/workflows/part5.yml/badge.svg?branch=main)](https://github.com/Naavamp/Book_Crawler/actions/workflows/part5.yml) [![part 6 results](https://github.com/Naavamp/Book_Crawler/actions/workflows/part6.yml/badge.svg?branch=main)](https://github.com/Naavamp/Book_Crawler/actions/workflows/part6.yml)

> **Final project:** start with [docs/FINAL_PROJECT.md](docs/FINAL_PROJECT.md) and [docs/CONTRACTS.md](docs/CONTRACTS.md).

One Python crawler for books.toscrape.com, written by six people. Each person owns one part (one file). The crawler visits every page of the site with four worker threads, stores every book and its category in a database, saves the totals to a file, and checks them: **1,000 books and 50 categories**.

## Setup

```
pip install -r requirements.txt
```

## The rule: keep the contract

The final-project contract is in [docs/CONTRACTS.md](docs/CONTRACTS.md). Write the bodies however you like, but **do not change a function's name, its arguments or what it returns** without telling every team that uses it, and update CONTRACTS.md in the same pull request.

The six parts below describe the class crawler built in the earlier parts. The final project starts from it; for the final project, CONTRACTS.md wins where the two differ.

## The six parts

| Part | File | Takes | Gives back |
|---|---|---|---|
| 1 | `settings.py` | — | `CrawlSettings()`: always the same object · `make_fetcher(url)`: a fetcher |
| 2 | `fetch.py` | a url | `(status, html)`; `html` is `None` when there is no page |
| 3 | `parsers.py` | html and its url | `find_links` → list of full urls · `read_book` → dict or `None` |
| 4 | `crawler.py` | the database, the counts | `visit(url)` → page dict (worker thread) · `crawl(db, counts)` → counts (main thread) |
| 5 | `book_database.py` | page, link and book values | `BookDB(path)` with `save_page`, `save_link`, `save_book`, `count`, `commit` |
| 6 | `results.py` | the database, the counts | `save_totals`, `load_totals`, `check` |

`main.py` puts them together. Merge in part order: 1, 2, 3, 4, 5, 6.

## Part 1: `settings.py`

```python
class CrawlSettings:
    """Read-only settings. Every call gives back the same object (a Singleton, made in __new__).
    Fields: start = "http://books.toscrape.com/index.html", workers = 4,
    delay = 0.2, max_pages = 2000, db_file = os.getenv("DATABASE_URL")"""


def make_fetcher(url):
    """Factory: picks the fetcher for a url, so no other part has to.
    A url that starts with "file:" gets a FileFetcher; any other url gets an HttpFetcher.
    Import them inside the function: from fetch import HttpFetcher, FileFetcher"""
```

## Part 2: `fetch.py`

Runs on a worker thread.

```python
class HttpFetcher:
    def fetch(self, url):
        """Returns (status, html). html is None when there is no page.
        Wait CrawlSettings().delay seconds first. No answer at all: (0, None).
        Set response.encoding = "utf-8" before response.text, or "£" comes out as "Â£"."""


class FileFetcher:
    """Reads a saved page from disk, for testing without the network."""
    def fetch(self, url):
        """Returns (200, html) for a file that exists, (404, None) for one that does not."""
```

## Part 3: `parsers.py`

Runs on a worker thread.

```python
def find_links(html, url):
    """Every link on the page, as a full url, once each, without the #part.
    Keep only links that start with "http" or "file:" (so no mailto: links)."""


def read_book(html, url):
    """The book's fields as a dict, or None if this is not a book page."""
```

A book page is one with `<article class="product_page">`. The fields:

| Key | Where it is on a book page | Type |
|---|---|---|
| `url` | the page's url | str |
| `upc` | the first `<td>` in the table | str |
| `title` | `<h1>` | str |
| `price` | `<p class="price_color">`, such as `£51.77` | float (`51.77`) |
| `rating` | `<p class="star-rating Three">`: the second class word | int, 1 to 5 |
| `in_stock` | `<p class="availability">` contains `In stock` | bool |
| `category` | the third link in `<ul class="breadcrumb">` | str |

## Part 4: `crawler.py`

Workers only fetch and read. Only the main thread changes the frontier, the seen set, the counts and the database, so nothing needs a lock.

```python
def visit(url):
    """Runs on a worker thread. Touches nothing shared.
    Returns {"url", "status", "links", "book"}: links is a list, book is a dict or None."""


def crawl(db, counts):
    """Runs on the main thread. Keeps every worker busy (submit + wait(FIRST_COMPLETED)).
    Only this function changes frontier, seen, counts and the database.
    counts has the keys pages, books, external, broken:
      pages    +1 for each page that came back with status 200
      books    +1 for each of those pages that was a book page
      broken   +1 for each page that did not come back with 200
      external +1 for each link to another site (each time it is seen)
    Returns counts."""
```

A page dict looks like this:

```python
{"url": "https://books.toscrape.com/...", "status": 200,
 "links": ["https://...", "https://..."],
 "book": {"url": ..., "upc": ..., "title": ..., "price": 51.77,
          "rating": 3, "in_stock": True, "category": "Poetry"}}   # or None
```

## Part 5: `book_database.py`

Only the main thread calls these.

```python
class BookDB:
    def __init__(self, path):
        """Opens the database and creates the four tables (dropping old ones)."""

    def save_page(self, url, status): ...
    def save_link(self, from_url, to_url): ...
    def save_book(self, book):
        """Insert the category if it is new, look up its id, then save the book with that id."""
    def count(self, table):
        """Number of rows in that table."""
    def commit(self): ...
```

The tables:

```sql
CREATE TABLE categories (id INTEGER PRIMARY KEY, name TEXT UNIQUE);
CREATE TABLE books (upc TEXT PRIMARY KEY, title TEXT, price REAL,
                    rating INTEGER, in_stock INTEGER, url TEXT,
                    category_id INTEGER REFERENCES categories(id));
CREATE TABLE pages (url TEXT PRIMARY KEY, status INTEGER);
CREATE TABLE links (from_url TEXT, to_url TEXT);
```

## Part 6: `results.py`

```python
def save_totals(db, counts, path="totals.json"):
    """Writes counts plus books_in_db and categories_in_db (from db.count) to a JSON file."""


def load_totals(path="totals.json"):
    """Reads the JSON back into a dict."""


def check(totals, books=1000, categories=50):
    """Prints ok, or FAIL: <books> books, <categories> categories (the numbers in the database).
    Returns True or False."""
```

## `main.py`

```python
import time

from crawler import crawl
from book_database import BookDB
from results import check, load_totals, save_totals
from settings import CrawlSettings

begin = time.perf_counter()
db = BookDB(CrawlSettings().db_file)
counts = crawl(db, {"pages": 0, "books": 0, "external": 0, "broken": 0})
print(counts)
print(f"time: {time.perf_counter() - begin:.1f} s")
save_totals(db, counts)
check(load_totals())
```

## Running the tests

Each part has its own test file in `tests/`. Run them from the repo folder.

| Part | File | Test file |
|------|------|-----------|
| 1 | `settings.py` | `tests/test_part1_settings.py` |
| 2 | `fetch.py` | `tests/test_part2_fetch.py` |
| 3 | `parsers.py` | `tests/test_part3_parsers.py` |
| 4 | `crawler.py` | `tests/test_part4_crawler.py` |
| 5 | `book_database.py` | `tests/test_part5_database.py` |
| 6 | `results.py` | `tests/test_part6_results.py` |

Your part's tests:

```
python -m unittest tests/test_part3_parsers.py -v
```

Every part's tests:

```
python -m unittest discover tests -v
```

A part that isn't written yet fails its tests. That's expected until its owner finishes it.

**Part 2, real site (optional).** One test tries the real site and is skipped unless you ask for it:

```
PowerShell:  $env:LIVE = "1"
Mac/Linux:   export LIVE=1
```

**Part 5 needs Postgres.** The part 5 tests are skipped unless `TEST_DATABASE_URL` names a Postgres database.
Use a separate, empty test database: `BookDB` drops and recreates its tables, so anything in it is lost.

```
PowerShell:  $env:TEST_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/books_test"
Mac/Linux:   export TEST_DATABASE_URL="postgresql://postgres:postgres@localhost:5432/books_test"
```

You don't need Postgres on your own computer: GitHub runs it for you (below).

**Database username and password.** Never put them in the code or in a commit. Each person keeps them
in a `.env` file in the repo folder, which git ignores and `load_dotenv()` reads when you run the code:

```
Mac/Linux:   cp .env.example .env
PowerShell:  Copy-Item .env.example .env
```

Then fill in `.env` with the real username and password (ask the team for them). `DATABASE_URL` is the
real database the crawler writes to; `TEST_DATABASE_URL` is an empty one the part 5 tests may wipe.
On GitHub the same values come from the repository's Actions secrets `DB_USER`, `DB_PASSWORD` and
`DATABASE_URL` (Settings, Secrets and variables, Actions).

**On GitHub.** A part's tests run on GitHub Actions only when that part's own files change (its `.py` file
or its test file), with a practice Postgres database for part 5. So a pull request that changes only
`parsers.py` runs only the part 3 check. Click a check to see which tests failed and why. The badges at the
top show each part's result on `main`. To run a part by hand: Actions tab, pick `partN`, Run workflow.

## How we work

1. Each person makes a branch named for their part, such as `part-3-parsers`.
2. Write your bodies. Keep every name, argument and return value above.
   The steps for each function are in its docstring, and the top of your file says when you're finished.
3. Run your part's tests until they say OK: `python -m unittest tests/test_part<N>_<name>.py -v`
   (for example `tests/test_part3_parsers.py`). See "Running the tests" above.
4. Open a pull request. The owner of a different part reviews it.
5. Merge in part order, 1 to 6. Then everyone pulls `main`, and `python main.py` is run once on the projector. It should end with `ok`.
