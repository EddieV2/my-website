#!/usr/bin/env python3
"""Checks for the supplement page (supps/). Run before pushing:
    python3 .github/scripts/check-supps.py
Fails on: missing local files, anything the site's CSP would block, unexpected
outbound hosts, a buy link in the wrong form, broken in-page anchors, a missing
noindex, or text colors under WCAG AA (4.5:1) in either theme."""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "supps/index.html"
HOSTS = {"evartanessian.dev", "www.amazon.com", "doi.org", "eur-lex.europa.eu"}
errors = []


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links, self.assets, self.robots = [], [], [], ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a":
            self.links.append(a.get("href", ""))
        if tag == "link":
            self.assets.append(a.get("href", ""))
        if tag == "script":
            if "src" not in a:
                errors.append("inline script: the CSP blocks it")
            self.assets.append(a.get("src", ""))
        if tag == "meta" and a.get("name") == "robots":
            self.robots = a.get("content", "")
        errors.extend(f"inline handler {k}: the CSP blocks it" for k in a if k.startswith("on"))


page = Page()
page.feed(PAGE.read_text())
if "noindex" not in page.robots:
    errors.append("noindex is missing")
if len(page.ids) != len(set(page.ids)):
    errors.append("duplicate id")
for ref in page.assets:
    if not ref.startswith("/") or not (ROOT / ref.lstrip("/")).is_file():
        errors.append(f"asset not found on this site: {ref!r}")
for href in page.links:
    url = urlparse(href)
    if href.startswith("#"):
        if href[1:] not in page.ids:
            errors.append(f"broken anchor: {href}")
    elif url.scheme != "https" or url.netloc not in HOSTS:
        errors.append(f"unexpected link: {href}")
    elif url.netloc == "www.amazon.com" and not re.fullmatch(r"/dp/[A-Z0-9]{10}", url.path):
        errors.append(f"not a plain product link: {href}")


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


css = (ROOT / "styles.css").read_text()
for name, selector in (("dark", ":root {"), ("light", ':root[data-theme="light"] {')):
    block = css.split(selector, 1)[1].split("}", 1)[0]
    t = dict(re.findall(r"--([\w-]+):\s*(#[0-9a-f]{6})\b", block))
    pairs = [(f, b) for f in ("text-hi", "text", "text-muted", "accent") for b in ("bg-0", "bg-1", "surface")]
    for fg, bg in pairs + [("btn-fg", "btn-bg")]:
        hi, lo = sorted((lum(t[fg]), lum(t[bg])), reverse=True)
        ratio = (hi + 0.05) / (lo + 0.05)
        if ratio < 4.5:
            errors.append(f"{name}: --{fg} on --{bg} is {ratio:.2f}:1")

if errors:
    sys.exit("FAIL\n" + "\n".join(errors))
print(f"PASS: {len(page.links)} links, {len(page.assets)} assets, both themes")
