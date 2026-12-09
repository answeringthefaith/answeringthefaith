source "https://rubygems.org"

# The site is now built by GitHub Actions (see .github/workflows/deploy.yml),
# so we use Jekyll itself instead of the "github-pages" gem. This allows
# our own plugin in _plugins/.
gem "jekyll", "~> 4.3"
gem "webrick"

group :jekyll_plugins do
  gem "jekyll-sitemap"
  gem "jekyll-feed"
  gem "jekyll-redirect-from"
end

# Link checker used by the deploy workflow (does not block publishing)
group :test do
  gem "html-proofer", "~> 5.0"
end
