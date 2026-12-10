#!/usr/bin/env python3
"""Set the site's domain in ONE step.   Usage:  python3 scripts/set_domain.py example.com
Use ONLY when you move to a custom domain. Updates CNAME, the `url:` line and clears `baseurl:` in _config.yml so canonicals, sitemap, feed, social tags,
IndexNow and the post-build checks all use the same address."""
import re, sys
from pathlib import Path
if len(sys.argv) != 2:
    sys.exit(__doc__)
d = sys.argv[1].strip().lower().removeprefix("https://").removeprefix("http://").strip("/")
if not re.fullmatch(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+", d):
    sys.exit(f"'{d}' does not look like a domain name (example: answeringthefaith.blog)")
root = Path(__file__).resolve().parent.parent
(root / "CNAME").write_text(d + "\n", encoding="utf-8")
cfg = root / "_config.yml"
s = cfg.read_text(encoding="utf-8")
s, n = re.subn(r'(?m)^url:.*$', f'url: "https://{d}"', s)
if n != 1:
    sys.exit("Could not find a single 'url:' line in _config.yml")
s = re.sub(r'(?m)^baseurl:.*$', 'baseurl: ""', s)  # a custom domain serves from the root
cfg.write_text(s, encoding="utf-8")
print(f"Domain set to {d}  (CNAME and _config.yml updated)")
