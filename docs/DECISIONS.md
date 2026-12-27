# Decisions

Each decision: what you chose, what else you considered, and why.

## Team A

- **Crawler:** Use a queue to keep track of pages waiting to be visited and a set to track URLs already seen. Considered: using a stack. Why: a queue lets us explore pages in breadth-first order, and a set makes checking visited URLs efficient.
- **Multiple sites:** Use multiple starting URLs and an approved site list. Considered: running a separate crawler for each site. Why: one general crawler can collect pages from different websites into the same database.
- **Page limit:** Count pages when they are submitted to workers. Considered: counting only completed pages. Why: multiple workers could otherwise exceed the page limit.
- **Database:** Keep existing records and update pages by URL. Considered: recreating the tables for every crawl. Why: previous pages need to remain available for searching.
- **Links:** Save every link occurrence, even if the destination has already been visited. Considered: saving each link only once. Why: the link map needs to count how often pages are linked.
- **Content cleanup:** Remove navigation, sidebars and recognized site branding using BeautifulSoup. Considered: saving all visible text. Why: unrelated content could affect search results.
- **Content hashing:** Use SHA-256 to compare existing and newly fetched page content. Considered: updating every page on every crawl. Why: unchanged pages do not need to be updated in the database.

## Team B

## Team C

- **Search engine:** Postgres full-text search. Considered: our own inverted index with TF-IDF and a heap; pgvector. Why: the goal is a working search product, and Postgres already handles word forms, ranking and previews. pgvector needs an embedding model and more setup.
- **Where the SQL lives:** in `GeneralDB` methods that Team C writes and Team A reviews; `search.py` calls them. Considered: SQL in `search.py`. Why: the crawler already works this way, and the contract test's fake database can stand in.
- **Matching:** a result contains all the words. Considered: any word; all words, then any word if nothing matches.
- **Ranking:** `ts_rank`, title weighted above text. It does not count rare words more, as TF-IDF would.
- **Results:** 10 by default. Considered: more pages of results.
- **Sites:** a search covers every site crawled (changed by the instructor; it was one site per search). First site: books.toscrape.com.
- **Autocomplete:** from page titles, the simplest choice. Considered: single words.
- **Still open:** the five test searches.
