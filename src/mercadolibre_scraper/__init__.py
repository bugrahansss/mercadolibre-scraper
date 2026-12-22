"""Scrape Mercado Libre Mexico search results (prices, discounts, shipping, ratings, sold counts) and product pages with Python."""

from .client import MercadoLibreScraper, ScrapeError
from .parser import (
    PAGE_SIZE, PRODUCT_FIELDS, SEARCH_FIELDS, PageError, parse_product, parse_search, product_url, search_url,
)

__version__ = "0.1.0"

__all__ = [
    "MercadoLibreScraper", "ScrapeError", "PageError", "SEARCH_FIELDS", "PRODUCT_FIELDS", "PAGE_SIZE",
    "parse_product", "parse_search", "product_url", "search_url",
]
