"""Part 1 - corpus statistics (not part of the submission). Run: python explore_part1.py"""
from collections import Counter

from kb.crawl import load_pages

pages = load_pages()
print("Total pages:", len(pages))

print("\n== Pages per section")
for section, n in Counter(p["section"] for p in pages).most_common():
    print(f"{n:4d}  {section}")

by_len = sorted(pages, key=lambda p: len(p["markdown"]))
print("\n== 3 shortest pages (characters)")
for p in by_len[:3]:
    print(f"{len(p['markdown']):6d}  {p['slug']}")
print("\n== 3 longest pages (characters)")
for p in by_len[-3:]:
    print(f"{len(p['markdown']):6d}  {p['slug']}")
print("\nTotal characters:", sum(len(p["markdown"]) for p in pages))

print("\n== Symbols found on the most pages")
symbols = Counter(s for p in pages for s in set(p["symbols"]))
for symbol, n in symbols.most_common(15):
    print(f"{n:4d}  {symbol}")
