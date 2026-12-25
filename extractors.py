import json
import re
from bs4 import BeautifulSoup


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

class BaseExtractor:
    kind = ""

    def __init__(self, soup, url):
        self.soup = soup
        self.url = url

#----------------------------------------

class TextExtractor(BaseExtractor):
    kind = "text"

    @classmethod
    def can_handle(cls, soup, url):
        return True

    def extract(self):
        soup = self.soup
        url = self.url

        title = ""
        if soup.title:
            title = soup.title.get_text(strip=True)

        text =  soup.get_text(separator=" ", strip=True)
        return {
            "title": title,
            "text": text
        }

#----------------------------------------

class ProductExtractor(BaseExtractor):
    kind = "product"

    @classmethod
    def can_handle(cls, soup, url):
        # check for Schema.org
        schema_type = get_schema_type(soup)
        if schema_type and schema_type.lower() == "product":
            return True

        # search for a single product page on books.toscrape.com
        if soup.select_one("article.product_page"):
            return True

        if soup.select_one("div.product-wrapper h4.price"):
            return True

        # search for a single product page on sandbox.oxylabs.io (and nonempty content)
        og_price = soup.find("meta", property="og:price")
        if og_price and og_price.get("content", "").strip():
            return True
        return False

    def extract(self):
        soup = self.soup
        url = self.url

        product = {
            "name": "",
            "price": None,
            "in_stock": False,
            "category": "",
            "url": url
        }

        # Parsing Schema.org JSON
        for script in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(script.string or "")
            except json.JSONDecodeError:
                continue

            if isinstance(data, dict) and str(data.get("@type", "")).lower() == "product":
                product["name"] = data.get("name", "")
                product["category"] = data.get("category", "")

                offers = data.get("offers", {})
                if isinstance(offers, list) and len(offers) > 0:
                    offers = offers[0]

                if isinstance(offers, dict):
                    # Handle both single Offer ("price") and AggregateOffer ("lowPrice")
                    raw_price = offers.get("price")
                    if raw_price is None:
                        raw_price = offers.get("lowPrice")
                    product["price"] = parse_price(raw_price)

                    availability = str(offers.get("availability", ""))
                    if "instock" in availability.lower():
                        product["in_stock"] = True
                return product

        # Parsing books.toscrape.com
        if soup.select_one("article.product_page"):
            name_html = soup.select_one("div.product_main h1")
            if name_html:
                product["name"] = name_html.get_text(strip=True)

            price_html = soup.select_one("p.price_color")
            if price_html:
                product["price"] = parse_price(price_html.get_text(strip=True))

            stock_html = soup.select_one("p.instock.availability")
            if stock_html:
                stock_text = stock_html.get_text(strip=True)
                if "in stock" in stock_text.lower():
                    product["in_stock"] = True

            # parses the navigation trail of a book that appears on every book page
            # ex: Home > Books > Poetry > A Light in the Attic
            breadcrumb_links = soup.select("ul.breadcrumb li a")
            if len(breadcrumb_links) >= 3:
                product["category"] = breadcrumb_links[2].get_text(strip=True)

        elif soup.select_one("div.product-wrapper h4.price"):
            name_html = soup.select_one("div.product-wrapper h4.title")
            if name_html:
                product["name"] = name_html.get_text(strip=True)

            price_html = soup.select_one("div.product-wrapper h4.price")
            if price_html:
                product["price"] = parse_price(price_html.get_text(strip=True))

            # Static test pages don't show out-of-stock flags, so default to True
            product["in_stock"] = True

        else:
            og_price = soup.find("meta", property="og:price")
            if og_price and og_price.get("content", "").strip():
                name_html = soup.select_one("h2.title")
                if name_html:
                    product["name"] = name_html.get_text(strip=True)

                product["price"] = parse_price(og_price.get("content"))

                og_availability = soup.find("meta", property="og:availability")
                if og_availability:
                    avail_text = og_availability.get("content", "")
                    if "instock" in avail_text.lower():
                        product["in_stock"] = True

                og_genre = soup.find("meta", property="og:genre")
                if og_genre:
                    genre_text = og_genre.get("content", "")
                    genre_text = genre_text.strip("[]").replace("'", "").replace('"', "")
                    if genre_text:
                        product["category"] = genre_text.split(",")[0].strip()


        return product
#----------------------------------------

class QuoteExtractor(BaseExtractor):
    kind = "quote"

    @classmethod
    def can_handle(cls, soup, url):
        # check if it has a Creative Work tag
        schema_type = get_schema_type(soup)
        if schema_type and schema_type.lower() == "creativework":
            return True

        # check if its a quote
        if soup.select_one("div.quote"):
            return True

        return False

    def extract(self):
        soup = self.soup
        url = self.url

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
            return cls(soup, url)
    return TextExtractor(soup, url)

def read_product(html, url):
    extractor = make_extractor(html, url)
    if extractor.kind != "product":
        return None
    return extractor.extract()