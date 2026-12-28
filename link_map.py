##Team A
# Contract: docs/CONTRACTS.md. Change what is inside the function, not its name,
# its arguments or what it gives back.


def top_linked(db, n):
    """The n pages most linked to, as a list of (url, link_count), most linked first.

    The links are a graph: each page is a node, and each link is an arrow from one page
    to another. This turns the arrows around, so every page has a list of the pages that
    link to it. The length of that list is the page's link count.

    A link found twice counts twice. Pages with the same count are in order of url.
    """
    linked_from = {}   # url -> the pages that link to it
    for from_url, to_url in db.get_links() or []:
        linked_from.setdefault(to_url, []).append(from_url)

    counts = [(url, len(pages)) for url, pages in linked_from.items()]
    counts.sort(key=lambda pair: (-pair[1], pair[0]))   # biggest count first, then by url
    return counts[:max(n, 0)]