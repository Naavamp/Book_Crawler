# Final Project Build Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The order of work for Teams A, B and C, from the class crawler to the class search engine. Teams use it to plan their milestones; the instructor uses it to check progress.

**Architecture:** Three teams build against one contract (`docs/CONTRACTS.md`). Team A owns the crawler, `GeneralDB` and the Flask screens; Team B owns `make_extractor` and products; Team C owns the full-text index, `search` and `suggest`. Every task is test-first and lands in its own pull request.

**Tech Stack:** Python 3, PostgreSQL on Neon (full-text search), unittest, Flask.

**Spec:** `docs/FINAL_PROJECT.md`, `docs/CONTRACTS.md`.

## Global Constraints

- Approved sites only; obey robots.txt; the class User-Agent; follow links between approved sites, never to any other site; at least 1 second between requests to one site; at most 2,000 pages a crawl, across all sites (FINAL_PROJECT.md "Which sites you may crawl").
- Never change a contract signature without updating `docs/CONTRACTS.md` in the same pull request.
- `tests/test_contract.py` passes after every pull request.
- Every choice the instructions ask for goes in `docs/DECISIONS.md`.

## Review Focus

1. One page that times out or returns 500 stops the whole crawl. Task A1 tests it.
2. A link found on five pages is saved once, so `top_linked` counts are wrong. Task A1 tests it.
3. Starting the program twice wipes the database. Task A2 tests it.
4. A price like "£51.77" or "Out of stock" text breaks `read_product`. Task B2 tests it.
5. A search for a word on no page, or an empty query, crashes. Task C2 tests it.

---

## Team A (Milestone 1 first: the dry-run found these blocking)

### Task A1: Crawler keeps going and counts every link

**Files:** Modify `crawler.py` (lines 28–31, 70, 81–85). Test: `tests/test_crawler_rules.py`.

**Produces:** `crawl()` returns counts with `pages`, `broken`, `links`.

- [ ] **Step 1:** Write `test_failing_page_counts_as_broken` (a fake fetch raises on one URL; assert the crawl finishes and `counts["broken"] == 1`) and `test_link_saved_every_time` (two pages link to the same URL; a fake DB records 2 `save_link` calls).
- [ ] **Step 2:** Run `python -m unittest tests.test_crawler_rules`. Expected: both FAIL.
- [ ] **Step 3:** Wrap `future.result()` in try/except, log and count as broken; move `db.save_link` out of the `if link not in seen` block.
- [ ] **Step 4:** Re-run. Expected: PASS.
- [ ] **Step 5:** Commit.

### Task A2: Polite crawling and the page limit

**Files:** Modify `settings.py` (lines 14–15), `fetch.py`, `crawler.py`. Test: `tests/test_crawler_rules.py`.

- [ ] **Step 1:** Write `test_stops_at_max_pages` (fake site of 30 pages with `max_pages` set to 20 for the test; assert `counts["pages"] == 20`), `test_follows_links_to_approved_site`, `test_does_not_follow_unapproved_site`, `test_robots_disallowed_not_fetched`, and `test_user_agent_sent`.
- [ ] **Step 2:** Run; expected FAIL.
- [ ] **Step 3:** Set `delay = 1`, keep `max_pages = 2000`; stop in `crawl()` when `counts["pages"] >= max_pages`; check robots.txt with `urllib.robotparser` and send the class User-Agent in `fetch.py`.
- [ ] **Step 4:** Run; expected PASS. Commit.

### Task A3: GeneralDB never drops data

**Files:** Modify `general_database.py` (line 7). Test: `tests/test_contract.py` (existing).

- [ ] **Step 1:** Write `test_second_connect_keeps_pages` (save a page, construct `GeneralDB` again, assert `count("pages") == 1`). Needs PostgreSQL; skip if none.
- [ ] **Step 2:** Delete the `DROP TABLE` line; use `CREATE TABLE IF NOT EXISTS`, including the `products` table.
- [ ] **Step 3:** Run on a machine with PostgreSQL; expected PASS. Commit.
- [ ] **Step 4:** Make `pages.url` unique so `save_page` updates a page crawled again, and make the url and title columns `TEXT`. Test both; commit.
- [ ] **Step 5:** Remove menus, sidebars and the site name from titles and text before saving. Test with a saved page; commit.

### Task A4: Screens and the whole-program test (Milestone 2–3)

**Files:** Create `app.py`, `tests/test_whole.py`.

- [ ] **Step 1:** `tests/test_whole.py`: crawl `tests/pages`, run `search(db, "<word on a test page>")`, assert that page is first.
- [ ] **Step 2:** Flask Search screen (calls `search()`, shows title, link, preview in order, and titles from `suggest()` while typing) and Products screen (calls `find_products`).
- [ ] **Step 3:** Run the full suite; commit.

## Team B

### Task B1: The second page type (Milestone 1–2)

**Files:** Modify `products.py` (replace the `QuoteExtractor` stub, or add a job or article extractor). Test: `tests/test_contract.py` plus `tests/test_extractors.py`.

**Consumes/Produces:** `make_extractor(html, url)` returns an object with `.kind` in `"product"`, `"text"`, `"job"`, `"quote"`, `"article"` and `.extract()` returning the keys in CONTRACTS.md.

- [ ] **Step 1:** Test: a saved page with schema.org data and one without; assert the right `.kind` for each.
- [ ] **Step 2:** Check schema.org JSON-LD / itemtype first, then the page itself. Write the rule in DECISIONS.md.
- [ ] **Step 3:** Run; commit.

### Task B2: read_product, save_product, find_products

**Files:** Modify `products.py`, `general_database.py` (`save_product`).

- [ ] **Step 1:** Tests: `read_product` gives a float price and a bool `in_stock` on books.toscrape and web-scraping.dev pages; the same product at two URLs saves once; `find_products(db, 10, 20)` returns only that range.
- [ ] **Step 2:** Implement; `find_products` keeps a price-sorted list and uses `bisect`.
- [ ] **Step 3:** Run; the expected failure in `test_contract.py` now passes; remove its `expectedFailure`. Commit.

## Team C

### Task C1: Test searches and the index

**Files:** Modify `search.py`, `general_database.py` (`build_search_index`). Create `tests/test_search.py`.

- [ ] **Step 1:** Write the five test searches with the expected first page (required before building).
- [ ] **Step 2:** Agree the new `GeneralDB` methods with Team A (contract change).
- [ ] **Step 3:** `build_index(db)` calls `db.build_search_index()`: add a `tsvector` column on `pages` (title weight A, text weight B) and a GIN index, only if missing. Test that running it twice works. Needs PostgreSQL.
- [ ] **Step 4:** Commit.

### Task C2: search(db, query, limit=10)

**Produces:** a list of dicts `url, title, score, preview`, best first.

- [ ] **Step 1:** Tests: a multi-word search returns only pages with all words; an empty query and an unknown word return `[]`; `limit` is obeyed.
- [ ] **Step 2:** `db.search_pages(query, limit)` uses `websearch_to_tsquery`, `ts_rank` and `ts_headline`; `search` turns the rows into dicts, and treats no rows (`None`) as `[]`.
- [ ] **Step 3:** Run the five test searches and `tests/test_contract.py`; commit.

### Task C3: suggest(db, prefix, limit=10)

- [ ] **Step 1:** Tests: titles that start with the prefix come back, whatever the case; an empty prefix returns `[]`.
- [ ] **Step 2:** Add the stub to `search.py`, the method to `GeneralDB` and the check to `tests/test_contract.py`, in the same pull request as the CONTRACTS.md change.
- [ ] **Step 3:** Run the tests; commit.

## Order across teams

Milestone 1: A1, A2, A3; B and C pass `test_contract.py` on stubs. Milestone 2: B1, C1, A4 step 1. Milestone 3: B2, C2, C3, A4 steps 2–3.
