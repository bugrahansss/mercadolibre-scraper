# mercadolibre-scraper

[![PyPI](https://img.shields.io/pypi/v/mercadolibre-scraper)](https://pypi.org/project/mercadolibre-scraper/)
[![Python](https://img.shields.io/pypi/pyversions/mercadolibre-scraper)](https://pypi.org/project/mercadolibre-scraper/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A Python scraper for [Mercado Libre México](https://www.mercadolibre.com.mx). Two jobs:

- **Search:** the first results page of any query or listado URL, up to 48 products: title, price, original price and percent off, installments ("meses sin intereses"), coupon, shipping label, free shipping, Mercado Libre Full fulfillment, rating, sold-quantity bucket, official store, condition (new, refurbished, open box), category and URL.
- **Product:** one product page: price, original price, discount, availability, condition, brand, color, rating with rating and review counts, sold label ("+5 mil"), return window and category path.

Output as Python dicts, JSON or CSV.

```bash
pip install mercadolibre-scraper
```

## Why a plain request fails

| Request | Result |
| --- | --- |
| `requests.get(...)` | 302 to `/gz/account-verification` |
| Scrape.do, default | 200, the full server-rendered page (about 2 MB for a search page) |

Pages are fetched through the [Scrape.do](https://scrape.do/?utm_source=github&utm_medium=readme&utm_campaign=mercadolibre-scraper) API, 1 credit per page.

## Where the data is

- **Search pages** (`listado.mercadolibre.com.mx/<query>`) carry their state as JSON in a `_n.ctx.r=` script. `appProps.pageProps.initialState.results` holds 48 "polycards". Each card has a `metadata` block (item id, catalog product id, category, URL, `tracks.sold_quantity`, shipping signals) and a list of `components`: `title`, `price_v2` (current price, previous price, `discount_pct`, installments), `shipping_v2`, `review_compacted` (the star rating), `seller` (only for official stores), `item_condition`, `promotions_poly_label` (coupons).
- **Product pages** (`/p/MLM…` catalog pages and `articulo.mercadolibre.com.mx/MLM-…` item pages) carry a schema.org `Product` JSON-LD block with price, availability, brand and `aggregateRating`; the original price and discount come from the `price` component, the sold label from the header.

## Quick start

```python
from mercadolibre_scraper import MercadoLibreScraper

ml = MercadoLibreScraper(token="YOUR_SCRAPEDO_TOKEN")  # or set SCRAPEDO_TOKEN

rows = ml.search("audifonos inalambricos")              # first page, up to 48 products
for r in rows[:3]:
    print(r["title"], r["price"], r["original_price"], r["discount_pct"], r["sold_quantity"])

item = ml.product(rows[0]["url"])                        # rating counts, sold label, return days
```

### Command line

```bash
export SCRAPEDO_TOKEN=your_token

mercadolibre-scraper search "audifonos inalambricos" "tenis nike" -f csv -o search.csv
mercadolibre-scraper search -i queries.txt -f csv -o search.csv
mercadolibre-scraper product "https://www.mercadolibre.com.mx/.../p/MLM29378214" -f csv -o products.csv
```

### Output

Search row (from the fictional test page in [`tests/fixtures`](tests/fixtures/search_page.html)):

```json
{
  "position": 1,
  "item_id": "MLM90000000",
  "product_id": "MLM80000000",
  "title": "Examplewerk Example Product 0",
  "price": 750,
  "original_price": 1000,
  "discount_pct": 25,
  "currency": "MXN",
  "installments": "3 meses sin intereses de $250",
  "free_shipping": true,
  "shipping": "Hoy · Gratis",
  "fulfillment": true,
  "rating": 4.5,
  "sold_quantity": 1000,
  "official_store": "Examplewerk",
  "condition": "Nuevo",
  "url": "https://www.mercadolibre.com.mx/examplewerk-example-product-0/p/MLM80000000"
}
```

## Traps

- **One page per query.** robots.txt disallows `_Desde_`, the paging segment, along with price-range, sort and several filter segments. The scraper refuses those URLs and reads the first 48 results; narrow with a more specific query or a category listado URL instead of paging.
- **`sold_quantity` is a bucket.** 1000 means "+1000 sold", not an exact count; the product page shows the same as "+1 mil vendidos".
- **No rating is not a bad rating.** Cards show the star average only once a product has enough reviews; grocery searches show it on few cards. The product page has the counts.
- **Two kinds of URLs.** Catalog pages (`/p/MLM…`) group offers for one product; item pages (`articulo…/MLM-…-_JM`) are one listing. Both parse the same way.
- **`official_store` is only filled for official stores.** Other sellers are not named on the cards, and this package does not collect seller or buyer details.

## Using it responsibly

The scraper only requests search and product pages that robots.txt allows, 3 seconds apart, and reads product data only: no review texts, no seller or buyer profiles. Read Mercado Libre's terms before any commercial or large-scale use and keep volumes modest. This is not legal advice.

## Run it with Scrape.do

Every page is one Scrape.do call at 1 credit: no proxy pool, no account-verification redirect to deal with, no browser to host. [Get 1000 free credits and start scraping with Scrape.do](https://dashboard.scrape.do/sign-up?utm_source=github&utm_medium=readme&utm_campaign=mercadolibre-scraper).

Also: [Apify actor](https://apify.com/scrapedo/mercadolibre-scraper) (no code) · [Hugging Face Space](https://huggingface.co/spaces/bugrahans/mercadolibre-scraper) (demo).

## License

MIT
