from bs4 import BeautifulSoup
from urllib.parse import urljoin, urldefrag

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
    Keep only links that start with "http" or "file:" (so no mailto: links)."""
    met_links = set()
    links = []
    soup = BeautifulSoup(html, 'html.parser')
    for tag in soup.find_all("a", href=True):
        link = urljoin(url, tag.get('href').strip())
        link = urldefrag(link).url
        if not link.startswith(('http','file:')) or link in met_links:
            continue
        links.append(link)
        met_links.add(link)

    return links
    


def read_book(html, url):
    """The book's fields as a dict, or None if this is not a book page."""
    book = {}
    soup = BeautifulSoup(html, 'html.parser')

    if not soup.find("article", class_="product_page"):
        return
        
    book["url"] = url

    links = soup.select("ul.breadcrumb a")
    category = links[2].get_text(strip=True)
    book["category"] = category
    book["title"] = soup.find("h1").get_text(strip=True)

    price = soup.find("p", class_="price_color")
    text = price.get_text(strip=True)
    price = float(text.replace("£", ""))
    book["price"] = price

    upc = soup.find("td").get_text(strip=True)
    book["upc"] = upc

    rating = soup.find("p", class_="star-rating")
    rating = rating["class"][1]
    num = 0
    match rating:
        case "One":
            num = 1
        case "Two":
            num = 2
        case "Three":
            num = 3
        case "Four":
            num = 4
        case "Five":
            num = 5
        case _:
            num = -1
    book["rating"] = num

    in_stock = soup.find("p", class_="instock availability").get_text(strip=True)
    is_in_stock = "In stock" in in_stock
    book["in_stock"] = is_in_stock

    return book 
