#Hannah

# What you're doing: given a page's html and its url, pull out
#   (a) every link on it, as full urls, and (b) the book's fields if it's a book page.
#   The test pages are saved copies in tests/pages - open them to see the html.
# One way to do it:
#   1. Open tests/pages/index.html and tests/pages/book.html and find each tag the steps name.
#   2. Write find_links, run the tests, fix until the TestFindLinks ones pass.
#   3. Write read_book one field at a time, running the tests after each.
#
# You're finished when:
#   [ ] python -m unittest tests/test_part3_parsers.py -v  shows OK
#   [ ] Your branch part-3-parsers has a pull request, reviewed by someone with another part
#
# Test this part:  python -m unittest tests/test_part3_parsers.py -v


def find_links(html, url):
    """Every link on the page, as a full url, once each, without the #part.
    Keep only links that start with "http" or "file:" (so no mailto: links).

    Steps (look up each one):
    1. from bs4 import BeautifulSoup, then soup = BeautifulSoup(html, "html.parser").
    2. soup.find_all("a", href=True): every <a> tag that has an href.
       tag["href"] gives you the href text.
    3. The hrefs are mostly relative, like "../../catalogue/page-2.html".
       from urllib.parse import urljoin, urldefrag
       urljoin(url, href) makes a full url from the page's url.
    4. urldefrag(full_url).url takes off the "#part".
    5. Keep only urls that start with "http" or "file:" (str.startswith).
    6. Each url only once, in the order they appear on the page.
       (A list plus a set to check "have I added this already?")
    7. Give back the list.
    """


def read_book(html, url):
    """The book's fields as a dict, or None if this is not a book page.

    Steps (look up each one; the README has the table of where each field is):
    1. soup = BeautifulSoup(html, "html.parser")
    2. soup.find("article", class_="product_page"): if it's None, give back None.
    3. title: soup.find("h1").get_text()
    4. upc: the first <td> on the page: soup.find("td").get_text()
    5. price: soup.find("p", class_="price_color").get_text() gives "£51.77".
       Take off the "£" and use float(...).
    6. rating: tag = soup.find("p", class_="star-rating"); tag["class"] is a list
       like ["star-rating", "Three"]. Turn the word into a number with a dict:
       {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
    7. in_stock: "In stock" in soup.find("p", class_="availability").get_text()
    8. category: soup.find("ul", class_="breadcrumb").find_all("a")[2].get_text()
       (Home, Books, then the category.)
    9. Use .strip() on text to take off spaces and newlines.
    10. Give back {"url": url, "upc": ..., "title": ..., "price": ...,
        "rating": ..., "in_stock": ..., "category": ...}
    """
