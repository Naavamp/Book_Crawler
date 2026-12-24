from bs4 import BeautifulSoup
from urllib.parse import urljoin, urldefrag, urlparse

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


def find_all_links(html, url):
    """Returns every link occurrence as a full URL, without the #part."""
    links = []
    soup = BeautifulSoup(html, 'html.parser')

    for tag in soup.find_all("a", href=True):
        try:
            link = urljoin(url, tag.get('href').strip())
            link = urldefrag(link).url

            if urlparse(link).scheme not in ("http", "https", "file"):
                continue

            links.append(link)

        except ValueError:
            continue

    return links


def find_links(html, url):
    """Every link on the page, as a full url, once each, without the #part.
    Keep only HTTP, HTTPS and file links."""
    return list(dict.fromkeys(find_all_links(html, url)))


def read_page(html, url):
    """The page's cleaned title and visible text."""
    soup = BeautifulSoup(html, 'html.parser')

    title = soup.title.get_text(" ", strip=True) if soup.title else None

    # Use site metadata to identify website branding.
    site = soup.find("meta", property="og:site_name")
    site_name = site.get("content", "").strip() if site else ""

    if title:
        title = " ".join(title.split())

        # Remove known site branding from the end of a title.
        site_names = [site_name, "Books to Scrape - Sandbox"]

        for name in site_names:
            if not name:
                continue

            for separator in (" | ", " - ", " – ", " — "):
                suffix = separator + name

                if title.casefold().endswith(suffix.casefold()):
                    title = title[:-len(suffix)].strip()
                    break

    # Remove code and common page navigation elements.
    for tag in soup.select(
        "script, style, noscript, nav, aside, footer, "
        "[role='navigation'], [role='complementary'], "
        "[role='banner'], [role='contentinfo'], "
        ".sidebar, #sidebar, .side_categories, "
        ".navbar, .breadcrumb, .breadcrumbs, "
        ".pagination, .pager"
    ):
        tag.decompose()

    # Remove site headers while preserving article headers.
    for tag in soup.find_all("header"):
        if not tag.find_parent(["article", "main", "section"]):
            tag.decompose()

    body = soup.body or soup
    text = body.get_text(" ", strip=True)

    return {"title": title, "text": text}
