"""Compare discounts and shipping across a few Mercado Libre Mexico searches.

    SCRAPEDO_TOKEN=... python examples/compare_queries.py "audifonos inalambricos" "tenis nike"
"""

import statistics
import sys

from mercadolibre_scraper import MercadoLibreScraper

queries = sys.argv[1:] or ["audifonos inalambricos", "smart tv 55 pulgadas"]
ml = MercadoLibreScraper()
for q in queries:
    rows = ml.search(q)
    off = [r["discount_pct"] for r in rows if r["discount_pct"]]
    print(f"{q}: {len(rows)} products, median price MXN {statistics.median(r['price'] for r in rows):,.0f}")
    print(f"  {len(off)} discounted (median {statistics.median(off) if off else 0}% off), "
          f"{sum(r['fulfillment'] for r in rows)} Full, {sum(1 for r in rows if r['official_store'])} official stores")
print(f"{ml.requests} requests", file=sys.stderr)
