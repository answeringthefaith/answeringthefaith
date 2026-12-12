#!/usr/bin/env python3
"""Post-build smoke checks for the generated static site (run after `jekyll build`).

FAILS the build for real problems on pages listed in sitemap.xml (the pages Google will see):
  - required files missing, duplicate sitemap URLs
  - a sitemap page whose file is missing
  - a sitemap page with no <title> or no meta description
  - a sitemap page whose front matter was NOT processed (file still starts with '---')

Only WARNS (never fails) about HTML files that are not in the sitemap, such as old
hand-made pages with spaces in their names. Search-engine verification files are ignored.
"""
from pathlib import Path
from urllib.parse import urlparse, unquote
import re
import sys

site = Path("_site")
errors, warnings = [], []

# Files that are meant to be bare HTML (no layout, no title, no description).
IGNORE = re.compile(r"^(google[0-9a-f]+|yandex_[0-9a-f]+|BingSiteAuth|404)\.(html|xml)$", re.I)

for name in ["index.html", "robots.txt", "sitemap.xml", "about/index.html", "articles/index.html"]:
    if not (site / name).is_file():
        errors.append(f"Missing generated file: {name}")

sitemap = site / "sitemap.xml"
xml = sitemap.read_text(encoding="utf-8") if sitemap.exists() else ""
def _cfg(key):
    m = re.search(r'(?m)^' + key + r':\s*"?([^"\n#]*?)"?\s*(?:#.*)?$', Path("_config.yml").read_text(encoding="utf-8"))
    return m.group(1).strip() if m else ""


SITE_URL = _cfg("url").rstrip("/")
BASEURL = _cfg("baseurl").strip("/")
ROOT_URL = SITE_URL + ("/" + BASEURL if BASEURL else "") + "/"
if not SITE_URL or ROOT_URL not in xml:
    errors.append(f"Sitemap does not contain the canonical site URL ({ROOT_URL})")
elif xml.count("<loc>") != xml.count("<loc>" + ROOT_URL):
    errors.append(f"Sitemap contains URLs that are not under {ROOT_URL} (mixed addresses cause canonical problems)")

urls = re.findall(r"<loc>(.*?)</loc>", xml)
if len(urls) != len(set(urls)):
    errors.append("Duplicate URLs found in sitemap")


def file_for(url):
    path = unquote(urlparse(url).path)
    if BASEURL and path.startswith("/" + BASEURL + "/"):
        path = path[len(BASEURL) + 1:]
    base = site / path.lstrip("/")
    for cand in ([base / "index.html"] if path.endswith("/") else [base, base.with_suffix(".html"), base / "index.html"]):
        if cand.is_file():
            return cand
    return None


checked = set()
for url in urls:
    f = file_for(url)
    if f is None:
        errors.append(f"Sitemap URL has no generated file: {url}")
        continue
    checked.add(f.resolve())
    data = f.read_text(encoding="utf-8", errors="replace")
    rel = f.relative_to(site)
    if data.lstrip("\ufeff\n\r ").startswith("---"):
        errors.append(f"Front matter not processed (check line 1 of the source file): {rel}")
        continue
    t = re.search(r"<title>(.*?)</title>", data, re.S)
    if not t or not t.group(1).strip():
        errors.append(f"Missing title: {rel}")
    if not re.search(r'<meta\s+name="description"\s+content="[^"]+"', data):
        errors.append(f"Missing meta description: {rel}")

# Everything else: informational only.
legacy = []
for f in sorted(site.rglob("*.html")):
    if f.resolve() in checked or IGNORE.match(f.name):
        continue
    if 'http-equiv="refresh"' in f.read_text(encoding="utf-8", errors="replace")[:2000]:
        continue  # redirect stub made by jekyll-redirect-from
    legacy.append(f.relative_to(site))
if legacy:
    warnings.append(
        f"{len(legacy)} HTML file(s) are published but not in the sitemap (old/hand-made pages). "
       "They are not checked (normal for noindex tag pages and the HTML sitemap page):"
    )
    warnings += [f"    {p}" for p in legacy[:25]]
    if len(legacy) > 25:
        warnings.append(f"    ... and {len(legacy) - 25} more")

for w in warnings:
    print("WARNING: " + w if not w.startswith("    ") else w)

if errors:
    print("SITE CHECK FAILED")
    for e in errors:
        print("- " + e)
    sys.exit(1)

print(f"SITE CHECK PASSED: {len(urls)} sitemap pages checked; {len(legacy)} unchecked legacy HTML file(s)")
