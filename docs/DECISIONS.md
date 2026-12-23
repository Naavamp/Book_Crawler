# Decisions

Each decision: what you chose, what else you considered, and why.

## Team A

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
