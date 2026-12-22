"""Command line entry point.

    mercadolibre-scraper search "audifonos inalambricos" -f csv -o audifonos.csv
    mercadolibre-scraper search -i queries.txt -f csv -o results.csv
    mercadolibre-scraper product "https://www.mercadolibre.com.mx/.../p/MLM29378214" [URL ...]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from typing import List, Optional

from . import __version__
from .client import TOKEN_ENV, MercadoLibreScraper, ScrapeError
from .parser import PRODUCT_FIELDS, SEARCH_FIELDS, PageError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mercadolibre-scraper",
                                     description="Scrape Mercado Libre Mexico search results and product pages into JSON or CSV.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("search", help="First results page (up to 48 items) for each query or listado URL")
    s.add_argument("refs", nargs="*", help="Search queries or listado.mercadolibre.com.mx URLs")
    s.add_argument("--max-rows", type=int, default=0, help="Keep at most this many rows per query (0 = all)")
    p = sub.add_parser("product", help="Product data from product pages")
    p.add_argument("refs", nargs="*", help="/p/MLM… URLs, articulo URLs or MLM catalog ids")
    for c in (s, p):
        c.add_argument("-i", "--input", help="Text file with one query or URL per line")
        c.add_argument("-t", "--token", help=f"Scrape.do API token (default: ${TOKEN_ENV})")
        c.add_argument("--delay", type=float, default=3.0, help="Seconds between requests")
        c.add_argument("-f", "--format", choices=("json", "csv"), default="json")
        c.add_argument("-o", "--output", help="Write to this file instead of stdout")
    return parser


def _refs(args) -> List[str]:
    refs = list(args.refs)
    if args.input:
        with open(args.input, encoding="utf-8") as handle:
            refs.extend(line.strip() for line in handle if line.strip() and not line.startswith("#"))
    return refs


def _write(rows, fields, fmt, stream) -> None:
    if fmt == "csv":
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ("; ".join(map(str, v)) if isinstance(v, list) else v) for k, v in row.items()})
    else:
        json.dump(rows, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        scraper = MercadoLibreScraper(token=args.token, delay=args.delay)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    refs = _refs(args)
    if not refs:
        print("Nothing to do: pass queries/URLs or -i FILE", file=sys.stderr)
        return 2
    rows: List[dict] = []
    failures = 0
    for ref in refs:
        try:
            if args.command == "search":
                rows.extend(scraper.search(ref, max_rows=args.max_rows))
            else:
                rows.append(scraper.product(ref))
        except (ScrapeError, PageError, ValueError) as exc:
            failures += 1
            print(f"{ref}: {exc}", file=sys.stderr)
    fields = SEARCH_FIELDS if args.command == "search" else PRODUCT_FIELDS
    if args.output:
        with open(args.output, "w", newline="", encoding="utf-8") as handle:
            _write(rows, fields, args.format, handle)
    else:
        _write(rows, fields, args.format, sys.stdout)
    print(f"{len(rows)} rows, {scraper.requests} requests", file=sys.stderr)
    return 1 if failures and not rows else 0


if __name__ == "__main__":
    sys.exit(main())
