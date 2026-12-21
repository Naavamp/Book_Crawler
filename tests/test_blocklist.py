from blocklist import is_blocked


def test_blocks_title_word_in_url():
    assert is_blocked("http://books.toscrape.com/catalogue/the-sex-lives-of-cannibals_123/index.html")


def test_allows_ordinary_title():
    assert not is_blocked("http://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html")


def test_does_not_match_inside_a_word():
    # "sussex" and "essex" contain "sex" but are not the word
    assert not is_blocked("http://books.toscrape.com/catalogue/a-history-of-sussex_5/index.html")
