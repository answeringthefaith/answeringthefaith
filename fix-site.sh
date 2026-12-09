#!/bin/sh
# Run once from the site root:  sh fix-site.sh
# 1. Remove hard-coded "author:" lines so every article uses author_full from _config.yml
find _articles -name '*.md' -exec sed -i '/^author:/d' {} +
# 2. Delete the two stray one-byte files left by an interrupted upload
rm -f articles/bible-study/o articles/christian-theology/trinity/r
# 3. Create the tag pages
python3 make-tag-pages.py
echo "Done. Now commit and push."
