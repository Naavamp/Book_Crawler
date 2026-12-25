# Final project: a class search engine

## What you are building

The class builds one general crawl and search engine together. It crawls many pages, following links from one approved site to another, saves every page and link in one database, recognizes product pages and pulls out their details, and lets you type words and get back the best pages in order. You start from the crawler the class already built, written in Python.

The work is split into three parts. Each team of two owns one part.

| Team | Part | Main data structures | Files |
| --- | --- | --- | --- |
| A | Crawler, link map and the screens | queue, set, graph | `crawler.py`, `link_map.py`, the screens |
| B | Page types and products | factory, sorted list | `products.py` |
| C | Index, search and ranking | inverted index (Postgres full-text search) | `search.py` |

This is how a search gets answered once all three parts are done:

1. Team A's crawler goes from page to page and from site to site, and saves every page and link. Pages from earlier crawls stay.
2. Team B's extractors work out what kind of page each one is (a product, a job posting, a quote or a plain page) and save its details.
3. Team C's full-text index records which words are on which pages.
4. Someone types words into Team A's search screen.
5. The screen calls Team C's search, which returns the best pages in order.

Each team is graded on its own part and on the whole program running from crawl to search. Each student also shows what she understands in a live demo.

## Rules for every team

### Start from the class crawler

The class crawler has to run from start to finish before anyone builds on it. In the first class, the whole class gets it running on one site together. Then each team works on its own part in the same repository.

### Agree on the contract before writing code

The contract is the list of functions and tables the parts use to talk to each other. Before anyone writes code, the class agrees on it and writes it in [CONTRACTS.md](CONTRACTS.md), which the README links to. After that, do not change a function's name, what it takes or what it gives back without telling every team that uses it. A change to the contract goes in CONTRACTS.md in the same pull request.


This is the starting contract. The class can change it before coding starts.

| Function | Team | Takes | Gives back |
| --- | --- | --- | --- |
| `crawl(db, counts)` | A | the database, a dict of counts | the counts |
| `top_linked(db, n)` | A | the database, how many | the `n` pages most linked to, with their link counts |
| `make_extractor(html, url)` | B | a page's html and url | the right extractor for that page |
| `read_product(html, url)` | B | a page's html and url | a product dict, or `None` if it is not a product page |
| `find_products(db, low, high)` | B | the database, a price range | the products in that range, cheapest first |
| `build_index(db)` | C | the database | nothing; the index is saved |
| `search(db, query, limit=10)` | C | the database, the words typed, how many | a list of results, best first: url, title, score, preview |

The shared tables are `pages` (url, status, title, text), `links` (from_url, to_url) and `products` (url, name, price, in_stock, category). Team C decides how to store the index.

Every contract function already exists as a stub that returns made-up data in the right shape (`link_map.py`, `products.py`, `search.py`). Build against the stubs, so no team waits for another, and replace your own team's stubs with real code. `python -m unittest tests/test_contract.py -v` checks that every contract function exists and returns the right shape. It passes on the stubs, and it has to keep passing on the real code.

### Build against the same test pages

The folder `tests/pages` holds the saved test pages. The class adds the rest (product pages, plain pages and one broken link) before Milestone 2. Every team builds and tests against these first, so no team has to wait for another team's part.

### One test runs the whole program

`tests/test_whole.py` crawls the saved pages, saves the products, builds the index, runs three searches and checks the results. Team A creates it at Milestone 2. After that, nothing is merged into `main` unless this test passes.

### Branches and reviews

- One branch per change, named for the work, not the person.
- Someone from a different team reviews every pull request. Nobody merges their own.
- Every pull request says which contract functions it touches.

### Which sites you may crawl

Crawl only these sites. One crawl can cover many of them: it follows links from page to page and from one approved site to another. A link to a site that is not on this list is saved but never followed:

- books.toscrape.com and quotes.toscrape.com
- web-scraping.dev and scrapeme.live (their product pages carry schema.org data as JSON-LD)
- en.wikipedia.org, article pages only (each carries a schema.org `Article` as JSON-LD). Read these warnings first:
  - It is a real site that real people use, not a practice sandbox. Never run more than one crawl at a time.
  - Follow only `/wiki/` article links. Skip pages whose names start with `Special:`, `Talk:`, `User:`, `File:` or `Wikipedia:`, and the edit and history pages.
  - Wikipedia blocks programs that send no clear user agent. Send one that names the class project and says what it is for.
  - The articles are written by anyone and are not filtered for the class. Keep the title blocklist on.
- webscraper.io/test-sites (the static pages)
- realpython.github.io/fake-jobs
- any other site the instructor approves first

Every crawl follows each site's own `robots.txt`, waits at least 1 second between requests to the same site, stops at the page limit (2,000 pages in total, across all sites, unless the instructor sets another), and sends a user agent that names the class project.

## Team A: crawler, link map and the screens

Team A makes the class crawler work across all the approved sites, saves the full link map, and builds the screens that run the program.

### Must do

- The crawler follows links from page to page and from one approved site to another. A link to a site that is not approved is saved and counted as external, but not followed.
- A crawl can start from more than one address, because many of the approved sites do not link to each other.
- Nothing in the crawler is written for one particular site. Changing or adding sites means changing only the settings.
- It follows each site's `robots.txt`, waits between requests to the same site, sends the class user agent, and stops at the page limit.
- One bad page never stops the crawl. A very long title, an odd character or a page that does not answer is logged, and the crawl goes on.
- Every link is saved each time it is found, not only the first time. `top_linked` counts them.
- Saved pages are kept between runs. Crawling a page again updates its row, so each url is in `pages` once.
- Menus, sidebars and the site name are removed from a page's title and text before they are saved.
- Urls and titles are saved as `TEXT`, with no 255-character limit.
- `top_linked(db, n)` returns the pages most linked to, using the links as a graph.

### The screens

Build a small Python web app (Flask) that runs on your computer. You may build the screens with AI. Start from the UI files already in the repository.

- **Search:** a box that calls `search()` and shows each result's title, link and preview, in the order `search()` returns them. As the user types, it shows the page titles `suggest()` returns. (Autocomplete is proposed by Team C)
- **Products:** a price range that calls `find_products()` and shows the products it returns.

The screens only call the contract functions. No searching, ranking or extracting inside the screen code, no made-up data, and no features that the other parts do not provide.

### Pick at least two

- **Resume:** if a crawl stops, the next run picks up where it left off, using the database.
- **Skip unchanged pages:** save a hash of each page and skip it on the next crawl if nothing changed.
- **Best pages first:** a priority queue decides which page to visit next.
- **Site report:** how many clicks each page is from the start page (breadth-first search), and every broken link with the page it was on.
- **Live crawl view:** connect the crawl screen to the crawl log so it shows pages as they are visited.

### In the demo

- Run a crawl that covers at least two approved sites, and show the page limit stopping it. Set a small limit for the demo.
- Follow one search from the search box to Team C's code and back to the screen.

## Team B: page types and products

Team B decides what kind of page each page is, and pulls out the details that kind of page has. Products are one type. Each extra type is another extractor.

### Page types and schema.org

A website can say what a page is about in a way programs can read. Search engines use this to show prices, ratings or job details right in their results. The names come from schema.org, a shared list of page types and their fields. Some of the types:

| Type | Some of its fields |
| --- | --- |
| `Product` | name, price, in stock, brand |
| `JobPosting` | title, company, location, date posted |
| `Article` | headline, author, date published |
| `Recipe` | name, ingredients, cooking time |
| `Event` | name, start date, location |

Most sites that use it put a hidden block in the page's html:

```html
<script type="application/ld+json">
{"@context": "https://schema.org", "@type": "Product",
 "name": "A Light in the Attic",
 "offers": {"price": "51.77", "priceCurrency": "GBP"}}
</script>
```

Other sites put it in html attributes instead, such as `itemtype="https://schema.org/Product"` on the part of the page that holds the product. Many pages have none at all, so the program also needs a second way to tell what a page is, from the page itself: where the price is, what the headings say, what the address looks like. Check each approved site's pages to see which way it uses.

### Must do

- `make_extractor(html, url)` is a factory. It looks at a page and returns the extractor for its type: a product extractor, an extractor for at least one other type (job postings, quotes or articles), and a text extractor (title and text) for any other page. A new page type is added by writing a new class, not by changing the crawler.
- Tell each type apart by checking for schema.org data first, then by the page itself when there is none. Write down in your decisions file how you tell each type.
- `read_product(html, url)` returns name, price, in stock and category. The price is a number, and in stock is `True` or `False`.
  - Not every page gives one price. In `tests/pages`, `product_scrapeme.html` has `"price": "63.00"` inside `offers`, but `product_web_scraping_dev.html` has an `AggregateOffer` with a `lowPrice` and a `highPrice` and no `price` at all. Handle both, and write down in your decisions file which number you save when a page gives a range.
- Products are saved in the `products` table. A product found at two addresses on the same site is saved once.
- `find_products(db, low, high)` keeps the products in a list sorted by price and uses binary search to find the range.
- It works on at least two approved shop sites, such as books.toscrape.com and web-scraping.dev.

The repository has an earlier `read_book` in `book_parser.py` that works on books.toscrape.com. You may start from it.

### Pick at least two

- **More page types:** a third or fourth type, such as quotes (text, author, tags) or articles (headline, author, date).
- **List pages:** recognize a page that lists many products, and handle it differently from a single product page.
- **Cheapest by category:** the cheapest product in each category.
- **Same product, two sites:** match products with the same name across sites.
- **Price changes:** on a second crawl, report which prices changed.

### In the demo

- Run your extractors on a product page from an approved site you did not use while building, and explain how the program decided what kind of page it is.
- Show the binary search finding a price range.

## Team C: index, search and ranking

Team C builds search on Postgres full-text search: an index of which words are on which pages, and the search that returns the best pages in order.

### Must do

- **Test searches first.** Before building, write five searches and the page you expect first for each. Use pages from at least two sites. Keep them in the tests, and run them after every change to the ranking.
- **Words:** use Postgres's `english` text search, which drops very common words like "the" and treats "book" and "books" as the same word.
- **The index:** a `tsvector` column on `pages`, made from the title and text, with a GIN index on it. A search does not read every page again.
- **Searching:** a search for one word or several. A result contains all the words.
- **Ranking:** `ts_rank`, with words in the title weighted higher than words in the text.
- **Top results:** at most 10 by default.
- **Preview:** `ts_headline` gives a short piece of text around the match.
- **Autocomplete:** suggest page titles as the user types.
- **All sites:** a search covers every page in the database, from every site crawled.
- **New pages:** pages saved by a later crawl can be searched too, without deleting the index and starting again.

### In the demo

- For a search you have not seen before, run it and explain why the first result beat the second.
- Explain what the `tsvector` column and the GIN index hold, and what the title weighting changes.

## Milestones, demo and grading

### Milestones

| Milestone | What is done | Due |
| --- | --- | --- |
| 1 | Teams formed. The contract is in CONTRACTS.md. Teams B and C: `tests/test_contract.py` passes on their stubs. The class crawler runs from start to finish on one approved site. | [due] |
| 2 | Each team's must-do work runs on the shared test pages and is merged. `tests/test_whole.py` passes. | [due] |
| 3 | The whole program runs on at least two approved sites, from crawl to the search screen, and one search finds pages from both. The extras you picked are done. | [due] |
| 4 | The live demo. | [due] |

### The demo

Each student does the demo herself:

1. The instructor picks a piece of your team's code. You explain what it does and why it is written that way.
2. You make a small change to it without AI, and say what will change before you run it.
3. You say what each of the other two parts takes in and gives back.

Then your team does the steps in its own "In the demo" section.

### Grading

| What | Who | Weight |
| --- | --- | --- |
| Your team's must-do work | team | 35% |
| Your team's picked extras | team | 15% |
| The whole program running from crawl to search | whole class | 15% |
| `docs/DECISIONS.md`, tests and reviewed pull requests | team | 10% |
| Your own demo | you | 25% |

### Rubric

Each row is scored out of 4, then multiplied by its weight. A 3 is a solid, complete piece of work. A 4 is for work that goes past that.

**Your team's must-do work (35%)**

| Score | What it looks like |
| --- | --- |
| 4 | Every must-do item in your team's section works on the test pages and on at least one approved site. The contract tests pass. Odd input (a broken page, a missing price, a word not in the index) is handled. The data structure your team is named for (queue and graph, factory and sorted list, hash map and heap) is used where the section says. |
| 3 | Every must-do item works on the test pages. One small case fails on a real site. |
| 2 | Most must-do items work. One is missing, or the named data structure is replaced by something simpler (for example, sorting everything instead of a heap or binary search). |
| 1 | Some code runs, but most must-do items do not work. |
| 0 | Nothing handed in, or the stubs are still in place. |

**Your team's picked extras (15%)**

| Score | What it looks like |
| --- | --- |
| 4 | The number of extras your section asks for, plus one more, all working and tested. |
| 3 | The number your section asks for, working and tested. |
| 2 | The number your section asks for, but one does not work or has no test. |
| 1 | Fewer than your section asks for, or none of them works. |
| 0 | None. |

**The whole program running from crawl to search (15%, same score for the whole class)**

| Score | What it looks like |
| --- | --- |
| 4 | On one approved site: crawl, save products, build the index, search from the screen and filter products by price, with no hand fixes in between. `tests/test_whole.py` passes on `main`. |
| 3 | The same, with one step that has to be run by hand. |
| 2 | Two parts work together, but not all three. |
| 1 | Each part runs on its own only. |
| 0 | It does not run. |

**`docs/DECISIONS.md`, tests and reviewed pull requests (10%)**

| Score | What it looks like |
| --- | --- |
| 4 | Every choice the instructions ask for is in DECISIONS.md with what else you considered and why. Every function your team owns has a test. Every pull request was reviewed by another team and says which contract functions it touches. |
| 3 | One of those is thin: a decision without its reason, a function without a test, or a pull request without a real review. |
| 2 | Two of those are thin. |
| 1 | DECISIONS.md is nearly empty, or most work was merged without review. |
| 0 | None of it. |

**Your own demo (25%, your own grade)**

| Score | What it looks like |
| --- | --- |
| 4 | You explain the code the instructor picks, line by line, and why it is written that way. You say what your change will do before you run it, and it does. You describe what each of the other two parts takes and gives back without notes. Your team's demo steps work. |
| 3 | The same, with one small gap: a hint needed, or a guess about the result that is close but not exact. |
| 2 | You can say what the code does but not why, or your change needs help to work. |
| 1 | You cannot explain the code you were given. |
| 0 | No demo. |

## AI

AI may be used for: debugging, test creation, research, learning about different functions, algorithm instruction, UI.

## Team Splits

#### Team A:

- Ariella Duskis
- Joelle Bensadon

#### Team B:

- Efrat Kreslavskiy
- Naava Green

#### Team C:

- Shulamit Khayyat
- Chani Lichtman

