"""Part 3 tests. Run from the repo folder: python -m unittest tests/test_part3_parsers.py -v

The pages are saved copies in tests/pages, so no network is needed."""
import unittest
from pathlib import Path

from parsers import find_links, find_all_links, read_page

PAGES = Path(__file__).parent / "pages"
SITE = "https://books.toscrape.com/"
BOOK_URL = SITE + "catalogue/a-light-in-the-attic_1000/index.html"


def page(name):
    return (PAGES / name).read_text(encoding="utf-8")


class TestFindLinks(unittest.TestCase):
    def setUp(self):
        self.links = find_links(page("index.html"), SITE + "index.html")
        self.assertIsInstance(self.links, list, "find_links should give back a list")

    def test_relative_links_become_full_urls(self):
        self.assertIn(SITE + "catalogue/page-2.html", self.links)
        self.assertIn(SITE + "catalogue/category/books/poetry_23/index.html", self.links)

    def test_no_hash_part(self):
        for link in self.links:
            self.assertNotIn("#", link)

    def test_each_link_once(self):
        self.assertEqual(len(self.links), len(set(self.links)))
        self.assertEqual(self.links.count(BOOK_URL), 1)

    def test_no_mailto(self):
        self.assertFalse(any(link.startswith("mailto:") for link in self.links))

    def test_keeps_links_to_other_sites(self):
        self.assertIn("https://www.example.com/about", self.links)

    def test_exact_list(self):
        self.assertEqual(self.links, [
            SITE + "index.html",
            SITE + "catalogue/category/books/poetry_23/index.html",
            SITE + "catalogue/category/books/travel_2/index.html",
            BOOK_URL,
            SITE + "catalogue/page-2.html",
            "https://www.example.com/about",
        ])

    def test_links_on_a_book_page_use_its_folder(self):
        links = find_links(page("book.html"), BOOK_URL)
        self.assertIn(SITE + "index.html", links)
        self.assertIn(SITE + "catalogue/category/books/poetry_23/index.html", links)
        # "#top" with the #part taken off is the page's own url, so it is in the list once
        self.assertEqual(links.count(BOOK_URL), 1)

    def test_navigation_links_are_still_collected(self):
        html = (
            '<nav><a href="/about">About</a></nav>'
            '<main><a href="/about">About us</a></main>'
        )
        links = find_all_links(html, SITE)
        self.assertEqual(links.count(SITE + "about"), 2)


class TestReadPage(unittest.TestCase):
    def test_title_and_text(self):
        html = ("<html><head><title>Hi</title></head>"
                "<body><h1>One</h1><p>Two</p></body></html>")
        self.assertEqual(read_page(html, SITE), {"title": "Hi", "text": "One Two"})

    def test_no_title(self):
        self.assertEqual(read_page("<p>Hi</p>", SITE), {"title": None, "text": "Hi"})

    def test_empty_page(self):
        self.assertEqual(read_page("", SITE), {"title": None, "text": ""})

    def test_code_is_not_text(self):
        html = ("<body><style>p {}</style><p>Hi</p>"
                "<script>x()</script><noscript>Turn on JavaScript</noscript></body>")
        self.assertEqual(read_page(html, SITE)["text"], "Hi")

    def test_saved_page(self):
        info = read_page(page("index.html"), SITE + "index.html")
        self.assertEqual(info["title"], "All products")
        self.assertIn("All products", info["text"])
        self.assertIn("£51.77", info["text"])

    def test_book_title_without_branding(self):
        info = read_page(page("book.html"), BOOK_URL)
        self.assertEqual(info["title"], "A Light in the Attic")

    def test_removes_navigation_and_sidebar(self):
        html = (
            "<body>"
            "<header>Website name</header>"
            "<nav>Home About Contact</nav>"
            "<aside>Related pages</aside>"
            "<main><h1>Book title</h1><p>Book description</p></main>"
            "<footer>Copyright notice</footer>"
            "</body>"
        )
        self.assertEqual(
            read_page(html, SITE)["text"],
            "Book title Book description"
        )

    def test_removes_class_based_navigation(self):
        html = (
            '<div class="sidebar">Categories</div>'
            '<div class="breadcrumb">Home Books</div>'
            '<div class="pagination">Next page</div>'
            '<article>Actual content</article>'
        )
        self.assertEqual(
            read_page(html, SITE)["text"],
            "Actual content"
        )

    def test_removes_site_name_from_metadata(self):
        html = (
            '<head>'
            '<title>Interesting Article | Example Site</title>'
            '<meta property="og:site_name" content="Example Site">'
            '</head><body>Article content</body>'
        )
        self.assertEqual(
            read_page(html, SITE)["title"],
            "Interesting Article"
        )

    def test_preserves_meaningful_title_separator(self):
        html = "<title>Python - A Beginner's Guide</title>"
        self.assertEqual(
            read_page(html, SITE)["title"],
            "Python - A Beginner's Guide"
        )

    def test_preserves_article_header(self):
        html = (
            "<article>"
            "<header><h1>Article title</h1></header>"
            "<p>Article content</p>"
            "</article>"
        )
        self.assertEqual(
            read_page(html, SITE)["text"],
            "Article title Article content"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
