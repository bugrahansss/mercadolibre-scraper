from pathlib import Path

import pytest

from mercadolibre_scraper import PageError, parse_product, parse_search, product_url, search_url

F = Path(__file__).parent / "fixtures"


def read(name):
    return (F / name).read_text(encoding="utf-8")


def test_search_cards():
    page = parse_search(read("search_page.html"))
    assert page["query"] == "example product" and page["page_count"] == 3
    rows = page["results"]
    assert [r["position"] for r in rows] == [1, 2, 3]
    a = rows[0]
    assert a["price"] == 750 and a["original_price"] == 1000 and a["discount_pct"] == 25
    assert a["installments"] == "3 meses sin intereses de $250" and a["shipping"] == "Hoy · Gratis"
    assert a["rating"] == 4.5 and a["official_store"] == "Examplewerk" and a["sold_quantity"] == 1000
    assert a["url"].startswith("https://www.mercadolibre.com.mx/") and a["fulfillment"] is True


def test_search_optional_fields():
    rows = parse_search(read("search_page.html"))["results"]
    b, c = rows[1], rows[2]
    assert b["original_price"] is None and b["rating"] is None and b["official_store"] is None
    assert b["price"] == 199.9 and b["fulfillment"] is False and b["condition"] == "Nuevo"
    assert c["condition"] == "Reacondicionado" and c["sold_quantity"] is None and c["rating"] == 5


def test_product():
    p = parse_product(read("product_page.html"))
    assert p["title"] == "Examplewerk Example Product 0" and p["brand"] == "Examplewerk"
    assert p["price"] == 750 and p["original_price"] == 1000 and p["discount_pct"] == 25
    assert p["rating_count"] == 120 and p["review_count"] == 80 and p["sold"] == "+5 mil"
    assert p["availability"] == "InStock" and p["condition"] == "New" and p["return_days"] == 30
    assert p["categories"] == ["Example Category", "Example Subcategory"]


def test_blocked():
    with pytest.raises(PageError):
        parse_search(read("blocked_page.html"))
    with pytest.raises(PageError):
        parse_product(read("blocked_page.html"))


def test_urls():
    assert search_url("Café  Molido!") == "https://listado.mercadolibre.com.mx/cafe-molido"
    assert search_url("https://listado.mercadolibre.com.mx/tenis-nike#D[A:tenis]") == "https://listado.mercadolibre.com.mx/tenis-nike"
    for bad in ["https://listado.mercadolibre.com.mx/cafe_Desde_49_NoIndex_True", "https://www.example.com/x", ""]:
        with pytest.raises(ValueError):
            search_url(bad)
    assert product_url("MLM80000000") == "https://www.mercadolibre.com.mx/p/MLM80000000"
    assert product_url("https://articulo.mercadolibre.com.mx/MLM-90000000-example-_JM?x=1").endswith("-_JM")
    with pytest.raises(ValueError):
        product_url("https://www.example.com/p/MLM1")
