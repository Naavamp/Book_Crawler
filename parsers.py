from bs4 import BeautifulSoup
import json
from urllib.parse import urljoin, urldefrag

def find_links(html, url):
    """Every link on the page, as a full url, once each, without the #part.
    Keep only links that start with "http" or "file:" (so no mailto: links)."""
    links = set()
    soup = BeautifulSoup(html, 'html.parser')
    for tag in soup.find_all("a", href=True):
        link = urljoin(url, tag.get('href').strip())
        link = urldefrag(url, link)
        if not 'https://' or 'file:' in link:
            continue
        links.add(link)

    return links
    


def read_book(html, url):
    """The book's fields as a dict, or None if this is not a book page."""
    book_info = {}
    soup = BeautifulSoup(html, 'html.parser')
        #for tag in soup.find_all("a", class_= ''):
    <article class="product_page">