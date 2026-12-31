##Team C
# Contract: docs/CONTRACTS.md. Change what is inside each function, not its name,
# its arguments or what it gives back.

# To use genai, run pip install -U google-genai in the terminal
from google import genai
from dotenv import load_dotenv

load_dotenv()

GEMINI_CLIENT = genai.Client()
GEMINI_MODEL = "gemini-3.5-flash-lite" # Light and cheap model - good for light work like classifying queries

def build_index(db):
    """Builds the index from the pages in the database and saves it. Gives back None.

    STUB: does nothing yet.
    """
    return None


def search(db, query, limit=10):
    """The best results for the words in query, best first, at most limit of them.
    Each result is {
                        "pages": [{"url", "title", "score", "preview"}, {"url", "title", "score", "preview"}],
                        "products": [{"url", "name", "price", "in_stock", "category", "score", "preview"},
                                        {"url", "name", "price", "in_stock", "category", "score", "preview"}],
                        "quotes": [{"url", "text", "author", "tags","score", "preview"},
                                        {"url", "text", "author", "tags","score", "preview"}]
                    }
    pages, products, and quotes lists will have at most limit contents
    and will be empty if the query does not fit into that category.
    """
    results = {
        "pages": [],
        "products": [],
        "quotes": []
    }
    if not query or not query.strip():
        return results

    results["pages"] = db.search_pages(query, limit)
    query_categories = _find_categories(query)
    if "product" in query_categories:
        results["products"] = db.search_products(query, limit)
    if "quote" in query_categories:
        results["quotes"] = db.search_quotes(query, limit)
    return results

def _find_categories(query):
    """
    Returns a list of all categories found in the query. Right now, we are looking for products and quotes.
    Returns an empty list if the query does not fit into any of the categories we are looking for.
    """
    prompt = (f"Please return all categories that the query {query} fits into. " +
               "Possible categories: product, quote. Result should be whichever category matches, or " +
               "multiple categories separated by whitespace if both match, or an empty string if none match.")
    interaction = GEMINI_CLIENT.interactions.create(
        model=GEMINI_MODEL,
        input=prompt
    )
    categories_list_str = interaction.output_text
    categories_list = categories_list_str.split()
    return categories_list