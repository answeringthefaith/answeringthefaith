#!/usr/bin/env python3
"""Creates one page per tag at tags/<tag>/index.html  (address: /tags/<tag>/).

Run from the site root:   python3 make-tag-pages.py
Run it again whenever you add an article with a NEW tag. Safe to run any time:
it only touches files inside tags/<tag>/ whose layout is "tag".
"""
import os, re, sys, glob, shutil
 
ROOT = os.path.dirname(os.path.abspath(__file__))

def slugify(s):                       # same result as Jekyll's slugify
    return re.sub(r'[\W_]+', '-', s, flags=re.UNICODE).strip('-').lower()

def front_matter(text):
    m = re.match(r'^---\s*\n(.*?)\n---\s*(\n|$)', text, re.S)
    return m.group(1) if m else ''

def read_tags(fm):
    lines = fm.split('\n')
    for i, line in enumerate(lines):
        m = re.match(r'^tags\s*:\s*(.*)$', line)
        if not m:
            continue
        rest = m.group(1).strip()
        if rest.startswith('['):
            inner = rest.strip()[1:]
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

tags = {}
files = glob.glob(os.path.join(ROOT, '_articles', '**', '*.md'), recursive=True) + \
        glob.glob(os.path.join(ROOT, '_articles', '**', '*.html'), recursive=True)
for f in files:
    with open(f, encoding='utf-8') as fh:
        for t in read_tags(front_matter(fh.read())):
            tags.setdefault(slugify(t), set()).add(t)

wanted = {}
for slug, names in tags.items():
    if not slug:
        continue
    if len(names) > 1:
        print('WARNING: these tags give the same address /tags/%s/ - use one spelling: %s' % (slug, sorted(names)))
    wanted[slug] = sorted(names)[0]

made = 0
for slug, name in sorted(wanted.items()):
    folder = os.path.join(ROOT, 'tags', slug)
    os.makedirs(folder, exist_ok=True)
    safe = name.replace('\\', '\\\\').replace('"', '\\"')
    body = ('---\nlayout: tag\ntag: "%s"\ntitle: "%s"\nseo_title: "%s Articles"\n'
            'excerpt: "Articles on %s from Answering the Faith: Christian apologetics and biblical theology."\n'
            'permalink: /tags/%s/\n---\n') % (safe, safe, safe, safe, slug)
    path = os.path.join(folder, 'index.html')
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else None
    if old != body:
        open(path, 'w', encoding='utf-8').write(body)
        made += 1

# remove tag pages for tags no article uses any more
removed = 0
tags_dir = os.path.join(ROOT, 'tags')
for name in os.listdir(tags_dir):
    p = os.path.join(tags_dir, name, 'index.html')
    if os.path.isfile(p) and name not in wanted and 'layout: tag' in open(p, encoding='utf-8').read():
        shutil.rmtree(os.path.join(tags_dir, name))
        removed += 1

print('Tag pages: %d tags, %d written/updated, %d removed.' % (len(wanted), made, removed))
