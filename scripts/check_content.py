#!/usr/bin/env python3
"""Checks every article before the site is built. Fails the deploy on real mistakes.
Run locally:  python3 scripts/check_content.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors, warns = [], []

def front_matter(text):
    m = re.match(r'^---\s*\n(.*?)\n---\s*(\n|$)', text, re.S)
    return m.group(1) if m else None

def slugify(s):
    return re.sub(r'[\W_]+', '-', s, flags=re.UNICODE).strip('-').lower()

def read_tags(fm):
    lines = fm.split('\n')
    for i, line in enumerate(lines):
        m = re.match(r'^tags\s*:\s*(.*)$', line)
        if not m:
            continue
        rest = m.group(1).strip()
        if rest.startswith('['):
            inner = rest[1:]
            inner = inner[:inner.rfind(']')] if ']' in inner else inner
            out = []
            for m2 in re.finditer(r'\s*(?:"([^"]*)"|\'([^\']*)\'|([^,]+?))\s*(?:,|$)', inner):
                v = next((x for x in m2.groups() if x), '').strip()
                if v:
                    out.append(v)
            return out
        out = []
        for nxt in lines[i + 1:]:
            mm = re.match(r'^\s*-\s*(.+?)\s*$', nxt)
            if not mm:
                break
            out.append(mm.group(1).strip('"\''))
        return out
    return []

files = sorted(glob.glob(os.path.join(ROOT, '_articles', '**', '*.md'), recursive=True) +
               glob.glob(os.path.join(ROOT, '_articles', '**', '*.html'), recursive=True))
if not files:
    errors.append('No articles found in _articles/')

titles, spell = {}, {}
for f in files:
    rel = os.path.relpath(f, ROOT)
    text = open(f, encoding='utf-8').read()
    fm = front_matter(text)
    if fm is None:
        errors.append('%s: missing the --- front matter block at the top' % rel); continue
    for key in ('title', 'date', 'excerpt'):
        if not re.search(r'^%s\s*:\s*\S' % key, fm, re.M):
            errors.append('%s: missing "%s:"' % (rel, key))
    if not re.match(r'^[a-z0-9-]+$', os.path.splitext(os.path.basename(f))[0]):
        errors.append('%s: file name must be lowercase letters, numbers and dashes only (no spaces)' % rel)
    for part in os.path.relpath(f, os.path.join(ROOT, '_articles')).split(os.sep)[:-1]:
        if not re.match(r'^[a-z0-9-]+$', part):
            errors.append('%s: folder "%s" must be lowercase letters, numbers and dashes only' % (rel, part))
    m = re.search(r'^title\s*:\s*(.+)$', fm, re.M)
    if m:
        t = m.group(1).strip().strip('"\'')
        if t in titles:
            warns.append('%s: same title as %s' % (rel, titles[t]))
        titles[t] = rel
    tg = read_tags(fm)
    for t in tg:
        spell.setdefault(slugify(t), set()).add(t)
    if len(tg) > 6:
        warns.append('%s: %d tags - keep to 6 or fewer (tags used once are noindexed and add nothing)' % (rel, len(tg)))
    body = text[len(fm) + 8:] if fm else text
    # The article layout now generates contextual, crawlable Related Reading links from shared tags/category.
    if not re.search(r'(?im)^(#{2,3}\s*|<h[23][^>]*>\s*)(sources|references|bibliography|notes)', body):
        warns.append('%s: no Sources/References section' % rel)
    # every folder needs its category page
    folder = os.path.relpath(os.path.dirname(f), os.path.join(ROOT, '_articles'))
    if folder != '.' and not os.path.exists(os.path.join(ROOT, 'articles', folder, 'index.html')):
        errors.append('%s: missing category page articles/%s/index.html (copy _templates/category-index.html)' % (rel, folder))

for slug, names in spell.items():
    if slug and len(names) > 1:
        warns.append('tags %s give the same address /tags/%s/ - use one spelling' % (sorted(names), slug))

# --- Front matter on pages: a colon followed by a space inside an unquoted value breaks the YAML.
# Jekyll then silently drops ALL the page's settings (layout, title...), so catch it here.
def _bad_yaml(path):
    t = open(path, encoding='utf-8', errors='replace').read()
    m = re.match(r'\A---\s*\n(.*?)\n---\s*(\n|$)', t, re.S)
    if not m:
        return []
    out = []
    for line in m.group(1).split('\n'):
        mm = re.match(r'^([A-Za-z_][\w-]*):\s+([^"\'\[{|>&*!#\s].*)$', line)
        if mm and re.search(r':(\s|$)', mm.group(2)):
            out.append('%s: "%s:" value contains ": " - wrap the whole value in double quotes' % (os.path.relpath(path, ROOT), mm.group(1)))
    return out

_pages = [f for ext in ('html', 'md') for f in glob.glob(os.path.join(ROOT, '**', '*.' + ext), recursive=True)
          if '_site' not in f and '/_templates/' not in f and '/node_modules/' not in f and '/vendor/' not in f
          and not os.path.basename(f) in ('README.md', 'HOW-TO-POST-ARTICLES.md')]
for _f in sorted(_pages):
    errors.extend(_bad_yaml(_f))

for w in warns:
    print('WARNING:', w)
for e in errors:
    print('ERROR:  ', e)
print('Checked %d articles: %d error(s), %d warning(s).' % (len(files), len(errors), len(warns)))
sys.exit(1 if errors else 0)
