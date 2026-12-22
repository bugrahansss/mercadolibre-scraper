"""Build small fictional Mercado Libre pages for the parser tests (no real products, sellers or people)."""
import json
from pathlib import Path

OUT = Path(__file__).parent / "fixtures"


def card(i, price, previous=None, rating=None, official=None, condition=None, sold=100, full=True):
    comps = [{"type": "title", "id": "title", "title": {"text": f"Examplewerk Example Product {i}"}}]
    pr = {"current_price": {"value": price, "currency": "MXN"}}
    if previous:
        pr["price_labels"] = [{"text": "{previous_price}", "values": [{"type": "price", "key": "previous_price", "price": {"value": previous, "currency": "MXN", "previous": True}}]}]
        pr["discount_pct"] = round(100 - price * 100 / previous)
        pr["installments"] = {"text": "3 meses sin intereses de {price}", "values": [{"key": "price", "type": "price", "price": {"value": round(price / 3, 2)}}]}
    comps.append({"type": "price", "id": "price_v2", "price": pr})
    comps.append({"type": "shipping_v2", "id": "shipping_v2", "shipping_v2": [{"text": "{pill} {icon_full}", "values": [{"type": "pill", "key": "pill", "pill": {"text": "{truck} Hoy | Gratis", "values": [{"type": "icon", "key": "truck", "icon": {"key": "truck"}}]}}, {"type": "icon", "key": "icon_full", "icon": {"key": "icon_full"}}]}]})
    if rating:
        comps.append({"type": "review_compacted", "id": "review_compacted", "review_compacted": {"text": "{icon_star_fill} {label} ", "values": [{"key": "icon_star_fill", "type": "icon", "icon": {"icon_id": "icon_star_fill"}}, {"key": "label", "type": "label", "label": {"text": str(rating)}}]}})
    if official:
        comps.append({"type": "seller", "id": "seller", "seller": {"text": "{label} {icon_cockade}", "values": [{"key": "icon_cockade", "type": "icon", "icon": {"icon_id": "icon_cockade", "alt_text": "Tienda oficial"}}, {"key": "label", "type": "label", "label": {"text": official}}]}})
    if condition:
        comps.append({"type": "item_condition", "id": "item_condition", "item_condition": {"text": condition}})
    meta = {"id": f"MLM9000000{i}", "product_id": f"MLM8000000{i}", "url": f"www.mercadolibre.com.mx/examplewerk-example-product-{i}/p/MLM8000000{i}",
            "tracks": {"sold_quantity": sold}, "signal": {"ship_fs": True, "ship_logistics": "full" if full else "xd_drop_off"},
            "is_pad": "false", "category_id": "MLM0000", "domain_id": "MLM-EXAMPLE_PRODUCTS"}
    return {"id": "POLYCARD", "polycard": {"metadata": meta, "components": comps}}


def search_page():
    results = [card(0, 750, previous=1000, rating=4.5, official="Examplewerk", sold=1000),
               card(1, 199.9, sold=50, full=False),
               {"id": "BILLBOARD"},
               card(2, 1200, previous=1500, rating=5.0, condition="Reacondicionado", sold=None)]
    state = {"query": "example product", "pagination": {"page_count": 3}, "results": results}
    ctx = {"title": "Example Product | MercadoLibre", "appProps": {"pageProps": {"initialState": state}}}
    return f"<!DOCTYPE html><html><head><title>Example</title></head><body>{'x' * 20000}<script>_n.ctx.r={json.dumps(ctx)};</script></body></html>"


def product_page():
    ld = {"@context": "https://schema.org", "@type": "Product", "name": "Examplewerk Example Product 0 ", "brand": "Examplewerk",
          "sku": "MLM80000000", "productID": "MLM80000000", "color": "Negro", "itemCondition": "https://schema.org/NewCondition",
          "aggregateRating": {"@type": "AggregateRating", "ratingValue": 4.5, "ratingCount": 120, "reviewCount": 80},
          "offers": {"@type": "Offer", "price": 750, "priceCurrency": "MXN", "availability": "https://schema.org/InStock",
                     "url": "https://www.mercadolibre.com.mx/examplewerk-example-product-0/p/MLM80000000",
                     "hasMerchantReturnPolicy": {"merchantReturnDays": 30}}}
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"position": 1, "item": {"name": "Example Category"}}, {"position": 2, "item": {"name": "Example Subcategory"}}]}
    comps = {"price": {"price": {"value": 750, "original_value": 1000, "currency_id": "MXN"}, "discount_label": {"value": 25}},
             "header": {"subtitle": "Nuevo  |  +5 mil vendidos"}}
    ctx = {"appProps": {"pageProps": {"initialState": {"components": comps}}}}
    return (f'<html><head><script type="application/ld+json">{json.dumps(ld)}</script>'
            f'<script type="application/ld+json">{json.dumps(crumbs)}</script></head><body>{"x" * 20000}'
            f"<script>_n.ctx.r={json.dumps(ctx)};</script></body></html>")


BLOCKED = '<html><head><title>Mercado Libre</title></head><body><a href="/gz/account-verification?go=x">Verifica</a></body></html>'

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (OUT / "search_page.html").write_text(search_page(), encoding="utf-8")
    (OUT / "product_page.html").write_text(product_page(), encoding="utf-8")
    (OUT / "blocked_page.html").write_text(BLOCKED, encoding="utf-8")
