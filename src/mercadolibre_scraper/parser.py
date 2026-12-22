"""Parse Mercado Libre Mexico search results and product pages.

Search pages (listado.mercadolibre.com.mx) carry their data as JSON in a ``_n.ctx.r=`` script:
``appProps.pageProps.initialState.results`` holds the cards ("polycards"), each with a
``metadata`` block (ids, category, url, sold quantity) and a list of ``components``
(title, price, shipping, rating, official store, condition).
Product pages carry a schema.org Product JSON-LD block and a ``price`` component with the
original (list) price. Only product data is read: no review texts, no buyer or seller people.
"""

from __future__ import annotations

import json
import re
import unicodedata
from typing import Dict, List, Optional
from urllib.parse import quote, urlsplit

SEARCH_BASE = "https://listado.mercadolibre.com.mx"
SITE = "https://www.mercadolibre.com.mx"
PAGE_SIZE = 48

SEARCH_FIELDS = [
    "position", "item_id", "product_id", "title", "price", "original_price", "discount_pct", "currency",
    "installments", "coupon", "free_shipping", "shipping", "fulfillment", "rating", "sold_quantity",
    "official_store", "condition", "is_ad", "category_id", "domain_id", "url", "query",
]
PRODUCT_FIELDS = [
    "product_id", "title", "brand", "price", "original_price", "discount_pct", "currency", "availability",
    "condition", "rating", "rating_count", "review_count", "sold", "color", "return_days", "categories", "url",
]

# listado robots.txt disallows paging (_Desde_) and these filter segments, among others.
DISALLOWED = ("_Desde_", "_PriceRange_", "_PriceMin_", "_PriceMax_", "_OrderId_", "_Discount_", "_FilterId_",
              "_CustId_", "_Installments_", "_ItemTypeID_", "_BestSellers_", "_DisplayType_", "_NoIndex_True")
BLOCKED_MARKERS = ("account-verification", "suspicious-traffic", "captcha", "Access Denied")


class PageError(ValueError):
    """The page is not the expected Mercado Libre page (blocked, missing or changed)."""


def _slug(query: str) -> str:
    text = unicodedata.normalize("NFKD", query).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[^a-z0-9\s-]", " ", text)
    return re.sub(r"[\s_]+", "-", text.strip()).strip("-")


def search_url(query: str) -> str:
    """A search URL for a free-text query, or a listado URL as given (checked against robots.txt)."""
    text = str(query).strip()
    if text.startswith("http"):
        parts = urlsplit(text)
        if parts.netloc != "listado.mercadolibre.com.mx":
            raise ValueError(f"Not a listado.mercadolibre.com.mx URL: {query}")
        url = f"{SEARCH_BASE}{parts.path}"
    else:
        slug = _slug(text)
        if not slug:
            raise ValueError("Empty search query")
        url = f"{SEARCH_BASE}/{quote(slug)}"
    for token in DISALLOWED:
        if token.lower() in url.lower():
            raise ValueError(f"robots.txt disallows {token} on listado URLs: {query}")
    if "mercadolibre" in urlsplit(url).path.lower() or "mercado-libre" in urlsplit(url).path.lower():
        raise ValueError(f"robots.txt disallows listado paths containing 'mercadolibre': {query}")
    return url


def product_url(ref: str) -> str:
    """A product page URL: a /p/MLM… catalog page or an articulo.mercadolibre.com.mx/MLM-… item page."""
    text = str(ref).strip().split("#")[0].split("?")[0]
    if re.fullmatch(r"MLM\d+", text):
        return f"{SITE}/p/{text}"
    if not text.startswith("http"):
        text = "https://" + text
    host = urlsplit(text).netloc
    if host == "www.mercadolibre.com.mx" and re.search(r"/p/MLM\d+$", text):
        return text
    if host == "articulo.mercadolibre.com.mx" and re.search(r"/MLM-\d+", text):
        return text
    raise ValueError(f"Not a Mercado Libre Mexico product URL: {ref}")


def _check(page_html: str) -> None:
    if len(page_html) < 20000 and any(m in page_html for m in BLOCKED_MARKERS):
        raise PageError("Blocked page (account verification) instead of Mercado Libre content")


def _state(page_html: str) -> Dict:
    start = page_html.find("_n.ctx.r=")
    if start < 0:
        raise PageError("No _n.ctx.r data in the page")
    data, _ = json.JSONDecoder().raw_decode(page_html, start + len("_n.ctx.r="))
    return data["appProps"]["pageProps"]["initialState"]


def _num(value) -> Optional[float]:
    try:
        n = float(value)
    except (TypeError, ValueError):
        return None
    return int(n) if n.is_integer() else round(n, 2)


def _fill(text: str, values: List[Dict]) -> str:
    """Fill a polycard template like '{label} {icon}' with its values; icons drop out."""
    out = text or ""
    for v in values or []:
        kind = v.get("type")
        if kind == "label":
            rep = v.get("label", {}).get("text", "")
        elif kind == "price":
            rep = f"${_num(v.get('price', {}).get('value'))}"
        elif kind == "pill":
            pill = v.get("pill", {})
            rep = _fill(pill.get("text", ""), pill.get("values"))
        else:
            rep = ""
        out = out.replace("{" + v.get("key", "") + "}", rep)
    out = re.sub(r"\{[^}]*\}", "", out).replace("|", "·")
    return re.sub(r"\s+", " ", out).strip(" ·")


def _card(card: Dict, position: int, query: Optional[str]) -> Optional[Dict]:
    poly = card.get("polycard") or {}
    meta = poly.get("metadata") or {}
    comps = {c.get("id"): c for c in poly.get("components") or []}
    if not meta.get("id") or "title" not in comps:
        return None
    price = (comps.get("price_v2") or {}).get("price") or {}
    previous = None
    for label in price.get("price_labels") or []:
        for v in label.get("values") or []:
            if v.get("price", {}).get("previous"):
                previous = _num(v["price"].get("value"))
    inst = price.get("installments")
    ship = (comps.get("shipping_v2") or {}).get("shipping_v2") or []
    shipping = " ".join(_fill(s.get("text", ""), s.get("values")) for s in ship).strip() or None
    signal = meta.get("signal") or {}
    review = (comps.get("review_compacted") or {}).get("review_compacted") or {}
    rating = next((v.get("label", {}).get("text") for v in review.get("values") or [] if v.get("type") == "label"), None)
    seller = (comps.get("seller") or {}).get("seller") or {}
    official = None
    if seller and any(v.get("icon", {}).get("icon_id") == "icon_cockade" for v in seller.get("values") or []):
        official = _fill(seller.get("text", ""), seller.get("values")) or None
    promo = (comps.get("promotions_poly_label") or {}).get("poly_label_component") or {}
    coupon = " ".join(_fill(l.get("text", ""), l.get("values")) for l in promo.get("labels") or []).strip() or None
    url = meta.get("url") or ""
    return {
        "position": position,
        "item_id": meta.get("id"),
        "product_id": meta.get("product_id"),
        "title": comps["title"].get("title", {}).get("text"),
        "price": _num(price.get("current_price", {}).get("value")),
        "original_price": previous,
        "discount_pct": price.get("discount_pct"),
        "currency": price.get("current_price", {}).get("currency"),
        "installments": _fill(inst.get("text", ""), inst.get("values")) if inst else None,
        "coupon": coupon,
        "free_shipping": bool(signal.get("ship_fs")) if "ship_fs" in signal else ("Gratis" in (shipping or "")),
        "shipping": shipping,
        "fulfillment": signal.get("ship_logistics") == "full",
        "rating": _num(rating),
        "sold_quantity": (meta.get("tracks") or {}).get("sold_quantity"),
        "official_store": official,
        "condition": (comps.get("item_condition") or {}).get("item_condition", {}).get("text") or "Nuevo",
        "is_ad": str(meta.get("is_pad")).lower() == "true",
        "category_id": meta.get("category_id"),
        "domain_id": meta.get("domain_id"),
        "url": ("https://" + url) if url and not url.startswith("http") else url,
        "query": query,
    }


def parse_search(page_html: str) -> Dict:
    """One search page: up to 48 cards plus the query, the result page count and the canonical URL."""
    _check(page_html)
    state = _state(page_html)
    query = state.get("query")
    rows = []
    for card in state.get("results") or []:
        if card.get("id") != "POLYCARD":
            continue
        row = _card(card, len(rows) + 1, query)
        if row:
            rows.append(row)
    pagination = state.get("pagination") or {}
    return {"query": query, "page_count": pagination.get("page_count"), "results": rows}


def parse_product(page_html: str) -> Dict:
    """Product data from a product page: JSON-LD Product plus the price component and header."""
    _check(page_html)
    product = None
    crumbs: List[str] = []
    for block in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page_html, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        if data.get("@type") == "Product":
            product = data
        elif data.get("@type") == "BreadcrumbList":
            crumbs = [e.get("item", {}).get("name", "").strip() for e in data.get("itemListElement") or []]
    if not product:
        raise PageError("No Product JSON-LD in the page (missing product or changed layout)")
    offer = product.get("offers") or {}
    rating = product.get("aggregateRating") or {}
    price_comp, header = {}, {}
    try:
        comps = _state(page_html).get("components") or {}
        price_comp = (comps.get("price") or {})
        header = comps.get("header") or {}
    except (PageError, ValueError, KeyError):
        pass
    price = _num(offer.get("price"))
    original = _num((price_comp.get("price") or {}).get("original_value"))
    sold = None
    m = re.search(r"\+?\s*([\d.,]+\s*(?:mil)?)\s+vendidos?", header.get("subtitle") or "")
    if m:
        sold = "+" + m.group(1).strip()
    condition = (product.get("itemCondition") or "").rsplit("/", 1)[-1].replace("Condition", "") or None
    return {
        "product_id": product.get("productID") or product.get("sku"),
        "title": (product.get("name") or "").strip(),
        "brand": product.get("brand"),
        "price": price,
        "original_price": original if original and price and original > price else None,
        "discount_pct": (price_comp.get("discount_label") or {}).get("value"),
        "currency": offer.get("priceCurrency"),
        "availability": (offer.get("availability") or "").rsplit("/", 1)[-1] or None,
        "condition": condition,
        "rating": _num(rating.get("ratingValue")),
        "rating_count": rating.get("ratingCount"),
        "review_count": rating.get("reviewCount"),
        "sold": sold,
        "color": product.get("color"),
        "return_days": (offer.get("hasMerchantReturnPolicy") or {}).get("merchantReturnDays"),
        "categories": crumbs,
        "url": offer.get("url"),
    }
