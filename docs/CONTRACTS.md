# Contracts

A contract is a function, or a table, that one team writes and another team uses. It says the function's name, what it takes and what it gives back. Each team can write the inside of its functions however it likes. The outside, which is what this page lists, only changes in the way described below.

The crawler was a lesson in why: every part passed its own tests, and the program still did not run, because the parts did not agree on how they talk to each other.

## The contract

Every function below except `suggest` already exists as a **stub**: it returns made-up data in the right shape. Build against the stubs, then replace your own team's stubs with real code. Never change another team's stub; ask them in an issue.

### Functions

| Function | File | Owner | Takes                                     | Gives back                                                                                                                                        |
| --- | --- | --- |-------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------|
| `crawl(db, counts)` | `crawler.py` | A | the database, a dict of counts            | the counts dict                                                                                                                                   |
| `top_linked(db, n)` | `link_map.py` | A | the database, how many                    | list of `(url, link_count)`, most linked first                                                                                                    |
| `make_extractor(html, url)` | `products.py` | B | a page's html and url                     | an object with `.kind` and `.extract()`: `.kind` is `"product"`, `"text"`, or the name of the other page type (`"job"`, `"quote"` or `"article"`) |
| `read_product(html, url)` | `products.py` | B | a page's html and url                     | a product dict, or `None` if it is not a product page                                                                                             |
| `find_products(db, low, high)` | `products.py` | B | the database, lowest and highest price    | list of product dicts, cheapest first                                                                                                             |
| `build_index(db)` | `search.py` | C | the database                              | `None`; the index is saved                                                                                                                        |
| `search(db, query, limit=10)` | `search.py` | C | the database, the words typed, how many   | list of result dicts, best first                                                                                                                  |
| `_find_categories(query)` | `search.py` | C | query                                     | list of categories that the query fits into                                                                                                       |
| `suggest(db, prefix, limit=10)` | `search.py` | C | the database, the letters typed, how many | list of page titles (strings) that start with `prefix`                                                                                            |

### The shapes

A **product dict**:

```python
{"url": "https://...", "name": "A Light in the Attic", "price": 51.77,
 "in_stock": True, "category": "Poetry"}
```

What `.extract()` gives back for each `.kind`:

| `.kind` | `.extract()` gives back |
| --- | --- |
| `"product"` | a product dict (below) |
| `"text"` | `{"title": ..., "text": ...}` |
| `"job"` | `{"url", "title", "company", "location", "date_posted"}` |
| `"quote"` | `{"url", "text", "author", "tags"}` (tags is a list of strings) |
| `"article"` | `{"url", "headline", "author", "date_published"}` |

Team B builds at least one of `"job"`, `"quote"` or `"article"`, and more if it picks "More page types". Every value is a string unless the table says otherwise.

A **result dict**:

```python
{
    "pages": [{"url", "title", "score", "preview"}, {"url", "title", "score", "preview"}],
    "products": [{"url", "name", "price", "in_stock", "category", "score", "preview"},
                {"url", "name", "price", "in_stock", "category", "score", "preview"}],
    "quotes": [{"url", "text", "author", "tags","score", "preview"},
                {"url", "text", "author", "tags","score", "preview"}]
}
```

`preview` comes from Postgres `ts_headline`, which puts `<b>` tags around the matched words.

### The database

The database class is `GeneralDB` in `general_database.py`.

> **Not built yet.** `GeneralDB` does not have `save_product` (Team B adds it, with the `products` table) or the three search methods (`build_search_index`, `search_pages`, `suggest_titles`) yet. `suggest` has no stub, and `tests/test_contract.py` does not check it or the search methods yet; Team C adds both. Until `save_product` exists, the test marks the database check as an expected failure.

These methods are part of the contract:

| Method                                | Owner | What it does                                                                                                                             |
|---------------------------------------| --- |------------------------------------------------------------------------------------------------------------------------------------------|
| `GeneralDB(address)`                  | A | connects, and creates any table that is missing. It never drops a table or deletes rows.                                                 |
| `save_page(url, status, title, text)` | A | saves one row in `pages`, or updates the row if the url is already saved                                                                 |
| `save_title(title)`                   | A | saves a page title (`crawler.py` calls it for each page that has one)                                                                    |
| `save_text(text)`                     | A | saves a page's text (`crawler.py` calls it for each page that has text)                                                                  |
| `save_link(from_url, to_url)`         | A | saves one row in `links`, every time a link is found                                                                                     |
| `save_product(product)`               | B | saves one product dict in `products`, once per product                                                                                   |
| `search_page(query, limit)`           | C | returns top few pages matching search query                                                                                              |
| `commit()`                            | A | saves the changes                                                                                                                        |
| `build_search_index()`                | C writes, A reviews | adds the `tsvector` column and GIN index if missing, and saves                                                                           |
| `search_pages(query, limit)`          | C writes, A reviews | returns list of dicts `{"url": url, "title": title, "score": score, "preview": preview}`, best first                                     |
| `search_products(query, limit)`       | C writes, A reviews | returns list of dicts `{"url", "name", "price", "in_stock", "category", "score", "preview"}`, best first                                 |
| `search_quotes(query, limit)`         | C writes, A reviews | returns list of dicts `{"url", "text", "author", "tags","score", "preview"}`, best first                                                 |
| `suggest_titles(prefix, limit)`       | C writes, A reviews | list of page titles                                                                                                                      |
| `get_products(self)`                  | A | Returns all saved products as a list of product dictionaries (see the product shape above). Order is unspecified; Team B sorts by price. |

| Table | Columns |
| --- | --- |
| `pages` | url (unique, `TEXT`), status, title (`TEXT`), text |
| `links` | from_url, to_url |
| `products` | url, name, price, in_stock, category |

`pages` holds the pages of every site crawled. `search` and `suggest` cover all of them.

Team C stores its index in Postgres: a `tsvector` column on `pages`, made from `title` and `text`, with a GIN index on it. No new table.

`tests/test_contract.py` checks every function and `GeneralDB` method in this file: that it exists, takes the agreed arguments (extra optional arguments after them are allowed), and gives back the agreed shape. It checks names, arguments and shapes only, not that the answers are right; each team's own tests do that. It must pass before any pull request is merged. Until `GeneralDB` is built, its check is marked as an expected failure; Team A removes that mark when it builds `GeneralDB`.

## How teams talk to each other

All of it is written down in GitHub, so anyone can see what was asked and what was agreed. If it was only said in class or in a chat, it was not agreed.

**Asking another team for something** (a new function, a bug, a question): open an issue with the **Request to another team** template, and label it with the team you are asking (`team-a`, `team-b`, `team-c`). The team that owns it answers in the issue.

**Changing the contract** (a new function, a new argument, a different return value):

1. Open an issue with the **Contract change** template. Say what changes, why, and which teams use it.
2. Every team that uses that function answers in the issue: OK, or what they need instead.
3. Once they agree, open one pull request that changes all of these together: this file, the stub or the real function, and `tests/test_contract.py`. Link the issue in it.
4. Someone from every affected team approves the pull request, and ticks their team's box in the pull request template. Then it is merged. GitHub does not check this for you (see below); the class rule is that nobody merges a contract change until every affected team's box is ticked.

**Everything else** (your own team's code, your extras): an ordinary pull request, reviewed by someone from another team.

**At the start of each class**, each team says in one or two sentences what it merged and whether it needs anything from another team. Anything new goes into an issue.

## Setup the instructor does once

- Create the labels `team-a`, `team-b`, `team-c` and `contract`.
- Fill in `.github/CODEOWNERS` with each team's GitHub usernames.
- In the repository's branch protection for `main`, turn on "Require a pull request before merging" and "Require review from Code Owners". GitHub then needs **one** approval from **any one** of the code owners listed for a changed file, not one from each team. So it stops a change that no owner has seen, but it does not make every team approve. The per-team approval is the class rule in step 4 above, recorded in the pull request template's team checkboxes.
