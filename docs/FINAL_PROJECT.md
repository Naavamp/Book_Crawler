# Final project: a class search engine

The class turns the crawler into one small search engine. It crawls a website, saves every page and link in the database, recognizes product pages and pulls out their details, and lets you type words and get back the best pages in order.

The work is split into three parts. Each team of two owns one part.

| Team | Part | Main data structures | Files |
| --- | --- | --- | --- |
| A | Crawler, link map and the screens | queue, set, graph | `crawler.py`, `link_map.py`, the screens |
| B | Page types and products | factory, sorted list | `products.py` |
| C | Index, search and ranking | hash map, heap | `search.py` |

How a search gets answered once all three parts are done:

1. Team A's crawler visits the site and saves every page and link.
2. Team B's extractors find the product pages and save each product's details.
3. Team C's index records which words are on which pages.
4. Someone types words into Team A's search screen.
5. The screen calls Team C's `search()`, which returns the best pages in order.

Each team is graded on its own part and on the whole program running from crawl to search. Each student also does a live demo.

## Before anyone writes code

1. Read [CONTRACTS.md](CONTRACTS.md). It lists every function the parts use to talk to each other, and how to change one.
2. The class agrees on the contract and merges it.
3. Every contract function already exists as a stub that returns made-up data in the right shape (`link_map.py`, `products.py`, `search.py`). Build against the stubs, so no team waits for another. Replace your own team's stubs with real code.
4. `python -m unittest tests/test_contract.py -v` checks that every contract function exists and returns the right shape. It passes on the stubs, and it has to keep passing on the real code.

## Rules for every team

- **Branches:** one branch per change, named for the work, not the person.
- **Reviews:** someone from a different team reviews every pull request. Nobody merges their own.
- **The contract:** changes follow the steps in [CONTRACTS.md](CONTRACTS.md). Never change a contract function's name, arguments or return value in an ordinary pull request.
- **Talking to other teams:** in GitHub issues, as [CONTRACTS.md](CONTRACTS.md) describes. If it is not written in an issue or a pull request, it was not agreed.

### Which sites you may crawl

Only these, one site per crawl, never following links to another site. Three of them are one section of a bigger site (webscraper.io/test-sites, realpython.github.io/fake-jobs, sandbox.oxylabs.io/products): there the crawl stays inside that section's path, not just on the same host.

- books.toscrape.com and quotes.toscrape.com
- sandbox.oxylabs.io/products
- webscraper.io/test-sites (the static pages)
- realpython.github.io/fake-jobs
- any other site the instructor approves first

Every crawl follows the site's `robots.txt`, waits at least 1 second between requests, stops at the page limit, and sends a user agent that names the class project.

### Using AI

You can use any AI tool for code, research and debugging. You own everything you hand in: "the AI wrote it" does not excuse a bug or a line you cannot explain. In the demo you explain code and change it without AI.

Each team keeps `docs/DECISIONS-TEAM-A.md` (or B, C). For every real choice, write what you picked, why, what you did not pick, and whether the idea came from you or from an AI.

## Team A: crawler, link map and the screens

**Must do**

- The crawler works on any approved site named in the settings, and stays inside the approved section of the site (same host and same starting path).
- Team A adds the crawl rules: it checks `robots.txt` before each request, sends the class user agent, waits at least 1 second between requests, and enforces `max_pages` (never saves more pages than that).
- One bad page never stops the crawl. A very long title, an odd character or a page that does not answer is logged, and the crawl goes on.
- Every link is saved each time it is found, not only the first time.
- `top_linked(db, n)` in `link_map.py` returns the pages most linked to.
- The screens (Flask or Streamlit, built with AI if you like): **Search** calls `search()`, **Products** calls `find_products()`, **Crawl** calls `crawl()`. The screens only call contract functions: no searching, ranking or extracting in screen code, and no made-up data once the real functions exist.

**Pick at least two:** resume a stopped crawl from the database · skip unchanged pages using a hash · a priority queue for which page to visit next · a site report (clicks from the start page by breadth-first search, and every broken link) · connect the crawl screen to the live crawl view.

**In the demo:** run a crawl and show the page limit stopping it. Follow one search from the search box to Team C's code and back.

## Team B: page types and products

**Must do**

- `make_extractor(html, url)` is a factory: a product extractor for a product page, a text extractor for any other page. A new page type is a new class, not a change to the crawler.
- Research how to tell a product page. Start with schema.org product data, then handle pages that do not have it.
- `read_product(html, url)` returns name, price (a number), in stock (`True`/`False`) and category.
- Products are saved once each, even when found at two addresses.
- `find_products(db, low, high)` keeps products in a list sorted by price and uses binary search to find the range. The database does not sort for this function.
- It works on at least two approved shop sites.

The repository's history has an earlier `read_book` (in `parsers.py`) that works on books.toscrape.com. You may start from it.

**Pick at least two:** quote pages (text, author, tags) · list pages that show many products · the cheapest product in each category · the same product on two sites · price changes between two crawls.

**In the demo:** run your extractors on a product page you did not use while building, and explain how the program decided its type. Show the binary search finding a price range.

## Team C: index, search and ranking

**Must do**

- Before building, write five searches on the test pages and the page you expect first for each. Keep them in the tests and run them after every ranking change.
- Split text into words, lower case, without punctuation. Decide what to do with words like "the" and with "book" and "books", and write it in your decisions file.
- The index: a dictionary from each word to the pages it is on and how many times. Store it so a search does not read every page again.
- Search for one word, and for several words (pages with all of them, using set intersection).
- Rank by how often the words appear, then add at least one improvement you can explain: rare words count more (TF-IDF), title matches count more, or more-linked pages count more (`top_linked`).
- Use a heap for the top results instead of sorting every match.
- Each result has a preview: a short piece of text around the first match.

**Pick at least one:** exact phrases · OR searches · autocomplete with a trie · "did you mean?" for a word not in the index.

**In the demo:** for a search you have not seen, say which page will come first and work out its score by hand, then run it. Explain why one result beat another.

## Milestones

| Milestone | What is done |
| --- | --- |
| 1 | Teams formed. `docs/CONTRACTS.md` merged. The crawler runs from start to finish on one approved site. |
| 2 | Each team's must-do work runs on the test pages and is merged. The contract test passes. |
| 3 | The whole program runs on one approved site, from crawl to the search screen. Your extras are done. |
| 4 | The live demo. |

## The demo

Each student, on her own:

1. Explains a piece of her team's code that the instructor picks.
2. Makes a small change to it without AI, and says what will change before running it.
3. Says what each of the other two parts takes in and gives back.

Then the team does the steps in its own "In the demo" list.
