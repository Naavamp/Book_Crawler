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
    


def read_page(html, url):
    """The page's title and visible text, as {"title", "text"}."""
    page_info = {}
    soup = BeautifulSoup(html, 'html.parser')
    title = soup.title.get_text(strip=True) if soup.title else None

    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    body = soup.body or soup
    text = body.get_text(" ", strip=True)

    page_info["title"] = title
    page_info["text"] = text
    return  page_info

    