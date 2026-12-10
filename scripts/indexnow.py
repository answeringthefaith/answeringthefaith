#!/usr/bin/env python3
"""Tell Bing, Yandex, Seznam, Naver and other IndexNow search engines about new or changed pages.

Used by .github/workflows/deploy.yml after every successful deploy. You can also run it by hand:

    python3 scripts/indexnow.py --changed          # pages changed since the last commit
    python3 scripts/indexnow.py --all              # every page in the sitemap
    python3 scripts/indexnow.py --check            # test that the key file opens on the live site
    python3 scripts/indexnow.py --dry-run --all    # show what would be sent, send nothing
    python3 scripts/indexnow.py https://answeringthefaith.blog/articles/x/y/   # specific URLs

The key is the name of the .txt file in the site root (a 32-character file such as 0dc4...txt)
whose only content is the same key. Nothing secret: IndexNow keys are public by design.
"""
import json, re, subprocess, sys, urllib.request, urllib.error
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
ENDPOINT = "https://api.indexnow.org/indexnow"
KEY_RE = re.compile(r"[A-Za-z0-9-]{8,128}")


def config_value(name):
    m = re.search(rf'(?m)^{name}:\s*"?([^"\n#]*?)"?\s*(#.*)?$', (ROOT / "_config.yml").read_text(encoding="utf-8"))
    return m.group(1).strip() if m else ""


def find_key():
    for f in sorted(ROOT.glob("*.txt")):
        stem = f.stem
        if KEY_RE.fullmatch(stem) and f.read_text(encoding="utf-8").strip() == stem:
            return stem
    sys.exit("No IndexNow key file found. Expected a root file like <key>.txt that contains <key>.")


def check_key_online(base, key):
    """Open the key file on the live site, exactly like the search engine will."""
    link = f"{base}/{key}.txt"
    try:
        with urllib.request.urlopen(link, timeout=30) as r:
            body = r.read().decode("utf-8", "replace").strip()
            ok = r.status == 200 and body == key
            print(f"Key file check: {link} -> HTTP {r.status}, content {'MATCHES' if body == key else 'DOES NOT MATCH'}")
            if r.geturl().rstrip('/') != link:
                print(f"   (redirected to {r.geturl()})")
            return ok
    except Exception as e:
        print(f"Key file check: {link} -> FAILED ({e})")
        print("   The site is not serving the key file. IndexNow will be rejected until this opens in a browser.")
        return False


def sitemap_urls(base):
    built = ROOT / "_site" / "sitemap.xml"
    if built.exists():
        data = built.read_bytes()
    else:  # no local build: read the live sitemap
        with urllib.request.urlopen(f"{base}/sitemap.xml", timeout=30) as r:
            data = r.read()
    tree = ET.fromstring(data)
    return [e.text.strip() for e in tree.iter() if e.tag.endswith("loc") and e.text]


def url_for(path, base):
    """_articles/a/b/c.md -> /articles/a/b/c/ ; articles/a/index.html -> /articles/a/ ; other pages as-is."""
    p = path.replace("\\", "/")
    if p.startswith("_articles/"):
        stem = re.sub(r"\.(md|markdown|html)$", "", p[len("_articles/"):])
        return f"{base}/articles/{stem}/"
    if p.endswith("index.html") and not p.startswith(("_", ".")):
        d = p[: -len("index.html")]
        return f"{base}/{d}" if d else f"{base}/"
    return None


def changed_urls(base):
    try:
        out = subprocess.run(["git", "diff", "--name-only", "--diff-filter=AMR", "HEAD~1", "HEAD"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    except Exception:
        return []
    urls = {u for u in (url_for(f, base) for f in out) if u}
    if any(f.startswith("_articles/") for f in out):  # lists that show new articles
        urls |= {f"{base}/", f"{base}/articles/", f"{base}/tags/"}
    return sorted(urls)


def main():
    args = sys.argv[1:]
    dry = "--dry-run" in args
    args = [a for a in args if a != "--dry-run"]
    url = config_value("url").rstrip("/")
    host = re.sub(r"^https?://", "", url)
    key = find_key()
    base = url

    if "--all" in args:
        urls = sitemap_urls(base)
    elif "--check" in args:
        check_key_online(base, key)
        return
    elif "--changed" in args or not args:
        urls = changed_urls(base)
    else:
        urls = [a for a in args if a.startswith("http")]

    urls = [u for u in dict.fromkeys(urls) if u.startswith(base + "/") or u == base]
    if not urls:
        print("IndexNow: no changed pages to submit.")
        print("   Only changed articles and category/home pages are sent. If you only changed")
        print("   workflow, script, CSS or layout files, nothing is sent. To send everything:")
        print("   Actions > Run workflow > tick 'Send EVERY page to IndexNow'.")
        return

    print(f"IndexNow: {len(urls)} URL(s) for {host}")
    for u in urls[:20]:
        print("  ", u)
    if len(urls) > 20:
        print(f"   ... and {len(urls) - 20} more")
    if dry:
        return

    check_key_online(base, key)

    for i in range(0, len(urls), 10000):
        body = json.dumps({"host": host, "key": key, "keyLocation": f"{base}/{key}.txt",
                           "urlList": urls[i:i + 10000]}).encode("utf-8")
        req = urllib.request.Request(ENDPOINT, data=body, method="POST",
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                print(f"IndexNow response: HTTP {r.status} (200/202 = accepted)")
        except urllib.error.HTTPError as e:
            hint = {403: "key file not reachable yet or key mismatch", 422: "URL host does not match the site",
                    429: "too many requests, try later"}.get(e.code, "")
            print(f"IndexNow response: HTTP {e.code} {hint}")
        except Exception as e:
            print("IndexNow failed:", e)
    # A failed ping never blocks publishing, so the script always exits normally.


if __name__ == "__main__":
    main()
