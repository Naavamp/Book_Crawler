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

