# frozen_string_literal: true
# Answering the Faith build helpers (needs the GitHub Actions build, see .github/workflows/deploy.yml)
#
#  1. Creates one page per tag at /tags/<tag>/  (replaces make-tag-pages.py)
#  2. {{ 'assets/css/style.css' | asset_v }}  -> short hash of the file, so browsers
#     only re-download CSS/JS when the file really changed
#  3. site.content_ver -> hash of all article content, used to cache search.json
require "digest"

module AnsweringTheFaith
  module AssetHash
    def asset_v(path)
      site = @context.registers[:site]
      file = File.join(site.source, path.to_s.sub(%r{\A/}, ""))
      File.file?(file) ? Digest::MD5.file(file).hexdigest[0, 10] : "1"
    end
  end

  class Builder < Jekyll::Generator
    safe true
    priority :normal

    def generate(site)
      articles = site.collections["articles"] ? site.collections["articles"].docs : []
      make_tag_pages(site, articles)
      stamp_content_version(site, articles)
    end

    private

    def make_tag_pages(site, articles)
      groups = {}
      articles.each do |doc|
        Array(doc.data["tags"]).each do |t|
          name = t.to_s.strip
          slug = Jekyll::Utils.slugify(name)
          next if slug.nil? || slug.empty?
          (groups[slug] ||= []) << name
        end
      end

      existing = site.pages.map(&:url)
      groups.sort.each do |slug, names|
        spellings = names.uniq.sort
        if spellings.size > 1
          Jekyll.logger.warn "Tags:", "same address /tags/#{slug}/ for #{spellings.inspect} - use one spelling"
        end
        url = "/tags/#{slug}/"
        next if existing.include?(url) # a hand-made page wins

        name = spellings.first
        page = Jekyll::PageWithoutAFile.new(site, site.source, File.join("tags", slug), "index.html")
        page.content = ""
        page.data.merge!(
          "layout"    => "tag",
          "tag"       => name,
          "title"     => name,
          "seo_title" => "#{name} Articles",
          "excerpt"   => "Articles on #{name} from Answering the Faith: Christian apologetics and biblical theology.",
          "permalink" => url
        )
        site.pages << page
      end
    end

    def stamp_content_version(site, articles)
      d = Digest::MD5.new
      articles.sort_by(&:relative_path).each do |doc|
        d << doc.relative_path << doc.data["title"].to_s << doc.data["date"].to_s <<
          doc.data["excerpt"].to_s << Array(doc.data["tags"]).join(",") << doc.content.to_s
      end
      %w[verses topics].each { |k| d << site.data[k].to_s }
      site.pages.select { |p| p.data["layout"] == "category" }.sort_by(&:url).each do |p|
        d << p.url << p.data["title"].to_s << p.data["description"].to_s
      end
      site.config["content_ver"] = d.hexdigest[0, 10]
    end
  end
end

Liquid::Template.register_filter(AnsweringTheFaith::AssetHash)
