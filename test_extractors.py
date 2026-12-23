from extractors import make_extractor


def run_test(label, html, url, expected_kind):
    extractor = make_extractor(html, url)
    data = extractor.extract()

    print(f"=== {label} ===")
    print(f"Kind: {extractor.kind} (expected: {expected_kind})")
    print(f"Data: {data}")

    if extractor.kind == expected_kind:
        print("Status: PASS\n")
    else:
        print("Status: FAIL\n")


# 1. Schema.org JSON-LD product
json_ld_html = """
<html>
  <head>
    <script type="application/ld+json">
      {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "Wireless Headphones",
        "category": "Electronics",
        "offers": {
          "price": "$99.99",
          "availability": "https://schema.org/InStock"
        }
      }
    </script>
  </head>
  <body></body>
</html>
"""
run_test("JSON-LD Product", json_ld_html, "https://example.com/headphones", "product")


# 2. books.toscrape.com product page
books_html = """
<html>
  <body>
    <ul class="breadcrumb">
      <li><a href="/">Home</a></li>
      <li><a href="/books">Books</a></li>
      <li><a href="/poetry">Poetry</a></li>
      <li class="active">A Light in the Attic</li>
    </ul>
    <article class="product_page">
      <div class="product_main">
        <h1>A Light in the Attic</h1>
        <p class="price_color">£51.77</p>
        <p class="instock availability">In stock (22 available)</p>
      </div>
    </article>
  </body>
</html>
"""
run_test("books.toscrape.com Product", books_html, "https://books.toscrape.com/book-1", "product")


# 3. sandbox.oxylabs.io product page
oxylabs_html = """
<html>
  <head>
    <meta property="og:price" content="91,99 €">
    <meta property="og:availability" content="InStock">
    <meta property="og:genre" content="['Action Adventure', 'Fantasy']">
  </head>
  <body>
    <h2 class="title">The Great Adventure</h2>
  </body>
</html>
"""
run_test("sandbox.oxylabs.io Product", oxylabs_html, "https://sandbox.oxylabs.io/product-1", "product")


# 4. quotes.toscrape.com quote page
quote_html = """
<html>
  <body>
    <div class="quote">
      <span class="text">"The world as we have created it is a process of our thinking."</span>
      <small class="author">Albert Einstein</small>
      <div class="tags">
        <a class="tag">change</a>
        <a class="tag">deep-thoughts</a>
        <a class="tag">thinking</a>
      </div>
    </div>
  </body>
</html>
"""
run_test("quotes.toscrape.com Quote", quote_html, "https://quotes.toscrape.com/", "quote")


# 5. Plain text fallback page
plain_html = """
<html>
  <head><title>About Us</title></head>
  <body>
    <h1>Welcome</h1>
    <p>This is just a normal text page with no product or quote.</p>
  </body>
</html>
"""
run_test("Text Fallback", plain_html, "https://example.com/about", "text")