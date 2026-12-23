import json
import re
from bs4 import BeautifulSoup
from unicodedata import category


def get_schema_type(soup):
    # check for JSON
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
            if isinstance(data, dict) and "@type" in data:
                return data["@type"]
        except json.JSONDecodeError:
            continue

    # check for HTML
    tag = soup.find(attrs={"itemtype": True})
    if tag:
        return tag["itemtype"].split("/")[-1] # returns item type as an HTML tag: "[https://schema.org/Product]"
                                              # or: "Product", "JobPosting", etc. based on how the html is set up

    return None

def parse_price(text): #to save price of a product no matter the symbols used [, . $ £]
    if not text:
        return None

    #Convert European comma decimals (91,99) to dots
    fixed = str(text).replace(",", ".")
    match = re.search(r"\d+(\.\d+)?", fixed)

    if match:
        return float(match.group(0))
    else:
        return None

#----------------------------------------

class TextExtractor:
    @classmethod
    def can_handle(cls, soup, url):
        return True

    def extract(self, soup, url):
        title = ""
        if soup.title:
            title = soup.title.get_text(strip=True)

        text =  soup.get_text(separator=" ", strip=True)
        return {
            "type": "text",
            "title": title,
            "text": text,
            "url": url
        }

#----------------------------------------

class ProductExtractor:
    @classmethod
    def can_handle(cls, soup, url):
        # check for Schema.org
        if get_schema_type(soup) == "Product":
            return True

        # search for a single product page on books.toscrape.com
        if soup.select_one("article.product_page"):
            return True

        # search for a single product page on sandbox.oxylabs.io (and nonempty content)
        og_price = soup.find("meta", property="og:price")
        if og_price and og_price.get("content", "").strip():
            return True
        return False

    def extract(self, soup, url):
        name = ""
        price = None
        in_stock = False
        category = ""

        return {
            "name": name,
            "price": price,          # float
            "in_stock": in_stock,    # bool
            "category": category,    # str
            "url": url
        }

#----------------------------------------

class QuoteExtractor:
    @classmethod
    def can_handle(cls, soup, url):
        # check if it has a Creative Work tag
        if get_schema_type(soup) == "CreativeWork":
            return True

        # check if its a quote
        if soup.select_one("div.quote"):
            return True

        return False

    def extract(self, soup, url):
        # find 1st quote block on the page
        quote_block = soup.select_one("div.quote")

        text = ""
        author = ""
        tags = []

        if quote_block:
            # extract quote text
            text_html = quote_block.select_one("span.text")
            if text_html:
                text = text_html.get_text(strip=True)

            # extract author
            author_html = quote_block.select_one("small.author")
            if author_html:
                author = author_html.get_text(strip=True)

            # extract all tags into a list of strings
            tag_elements = quote_block.select("a.tag")
            for tag_html in tag_elements:
                tag_name = tag_html.get_text(strip=True)
                tags.append(tag_name)

        return {
            "url": url,
            "text": text,
            "author": author,
            "tags": tags
        }

EXTRACTORS = [
    ProductExtractor,
    QuoteExtractor,
    TextExtractor     #last bec always returns True
]

#----------------------------------------

def make_extractor(html, url):
    soup = BeautifulSoup(html, "html.parser")
    for cls in EXTRACTORS:
        if cls.can_handle(soup, url):
            return cls()
    return TextExtractor()