#!/usr/bin/env python3
"""Build standalone blog pages for renderexteriors.ca. Standard library only.

  tools/blog.py add <draft-folder>   add one drafted post (card.html + modal.html,
                                     the format render-blog already writes)

Never commits or pushes. Refuses to overwrite an existing post page.
"""
import html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://renderexteriors.ca/"
# id -> (slug, share image, date corrected or None)
KNOWN = {
    "post-gutters-winter": ("when-to-clean-gutters-richmond", "images/before-after/gutter-cleaning.jpg", None),
    "post-moss": ("why-roof-moss-keeps-coming-back", "images/Roof_diff.jpg", None),
    "post-softwash": ("soft-wash-vs-pressure-washing-roofs", "images/Roof_diff.jpg", "2026-12-25"),
    "post-strata": ("strata-exterior-before-depreciation-report", "images/before-after/house-wash.jpg", "2026-12-25"),
    "post-water": ("exterior-cleaning-stage-3-water-restrictions", "images/before-after/paver-driveway.jpg", "2026-12-25"),
}
DEFAULT_IMAGE = "images/before-after/house-wash.jpg"
MONTHS = "January February March April May June July August September October November December".split()


def slug_for(pid):
    return KNOWN[pid][0] if pid in KNOWN else pid.removeprefix("post-")


def one(pattern, text, what):
    m = re.search(pattern, text, re.S)
    if not m:
        sys.exit(f"Could not find {what}")
    return m.group(1).strip()


def plain(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def iso_date(text):
    m = re.search(r"([A-Z][a-z]+) (\d{1,2}), (\d{4})", text)
    if m and m.group(1) in MONTHS:
        return f"{m.group(3)}-{MONTHS.index(m.group(1)) + 1:02d}-{int(m.group(2)):02d}"
    m = re.search(r"(\d{4}) 年 (\d{1,2}) 月 (\d{1,2}) 日", text)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    sys.exit(f"Unrecognised date: {text}")


def describe(text, limit):
    """Whole sentences up to the limit, so descriptions never end mid-thought."""
    out = ""
    for s in re.findall(r".+?(?:[.!?](?=\s|$)|[。！？]|$)", text):
        if out and len(out) + len(s) > limit:
            break
        out += s
    return out.strip()


def deeper(fragment):
    """Rewrite page-relative links for a page one folder down."""
    return re.sub(r'\b(href|src)="(?!https?:|tel:|mailto:|#|/|data:)([^"]+)"', r'\1="../\2"', fragment)


def fix_post_links(fragment):
    """Pop-up 'Continue Reading' links become links to the sibling page."""
    return re.sub(r'<a href="#" onclick="[^"]*openPost\(\'([^\']+)\'\)">',
                  lambda m: f'<a href="{slug_for(m.group(1))}.html">', fragment)


def parse_modal(m):
    return {
        "id": one(r'class="post-overlay" id="([^"]+)"', m, "post id"),
        "tag": one(r'class="post-tag">(.*?)</span>', m, "tag"),
        "title": one(r"<h1>(.*?)</h1>", m, "title"),
        "meta": one(r'class="post-meta">(.*?)</div>', m, "date line"),
        "body": one(r'class="post-body">(.*?)</div>\s*<div class="post-cta"', m, "body"),
        "cta": one(r'class="post-cta">(.*?)</div>', m, "call to action"),
        "related": one(r'class="post-related-links">(.*?)</div>', m, "related links"),
    }


def shell(lang):
    """Reuse the header and footer of the live news page, so posts always match it."""
    src = (ROOT / ("zh/news.html" if lang == "zh" else "news.html")).read_text("utf8")
    return (deeper(one(r"(<header>.*?</header>)", src, "header")),
            deeper(one(r"(<footer>.*?</footer>)", src, "footer")))


def render(post, summary, lang, has_twin):
    slug = slug_for(post["id"])
    zh = lang == "zh"
    header, footer = shell(lang)
    image, modified = KNOWN.get(post["id"], (None, DEFAULT_IMAGE, None))[1:]
    en_url, zh_url = f"{SITE}blog/{slug}.html", f"{SITE}zh/blog/{slug}.html"
    url = zh_url if zh else en_url
    up = "../../" if zh else "../"
    title, desc = plain(post["title"]), describe(plain(summary), 80 if zh else 165)
    published = iso_date(post["meta"])
    if has_twin:  # language switcher goes to the same article, not the news index
        other = f"../../blog/{slug}.html" if zh else f"../zh/blog/{slug}.html"
        if zh:
            header = header.replace('href="../../news.html"', f'href="{other}"')
        else:
            header = header.replace('href="../zh/news.html"', f'href="{other}"')
    alternates = "" if not has_twin else (
        f'\n    <link rel="alternate" hreflang="en" href="{en_url}">'
        f'\n    <link rel="alternate" hreflang="zh" href="{zh_url}">'
        f'\n    <link rel="alternate" hreflang="x-default" href="{en_url}">')
    org = {"@type": "Organization", "name": "Render Exteriors", "url": SITE,
           "logo": {"@type": "ImageObject", "url": SITE + "images/render-logo.png"}}
    news_url = SITE + ("zh/news.html" if zh else "news.html")
    schema = {"@context": "https://schema.org", "@graph": [
        {"@type": "BlogPosting", "headline": title, "description": desc, "image": SITE + image,
         "datePublished": published, "dateModified": modified or published,
         "inLanguage": "zh" if zh else "en-CA", "mainEntityOfPage": url,
         "author": {"@type": "Person", "name": "Daniel Yu", "url": SITE}, "publisher": org},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "首页" if zh else "Home", "item": SITE + ("zh/" if zh else "")},
            {"@type": "ListItem", "position": 2, "name": "资讯" if zh else "News", "item": news_url},
            {"@type": "ListItem", "position": 3, "name": title, "item": url}]}]}
    ld = json.dumps(schema, ensure_ascii=False, indent=2).replace("</", "<\\/")
    esc = html.escape
    return f"""<!DOCTYPE html>
<html lang="{'zh' if zh else 'en-CA'}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{esc(title, quote=False)} | Render Exteriors</title>
    <meta name="description" content="{esc(desc)}">
    <link rel="canonical" href="{url}">{alternates}
    <meta property="og:type" content="article">
    <meta property="og:site_name" content="Render Exteriors">
    <meta property="og:title" content="{esc(title)}">
    <meta property="og:description" content="{esc(desc)}">
    <meta property="og:url" content="{url}">
    <meta property="og:image" content="{SITE}{image}">
    <meta property="article:published_time" content="{published}">
    <meta name="twitter:card" content="summary_large_image">
    <link rel="stylesheet" href="{up}style-v4.css?v=18">
    <link rel="stylesheet" href="{up}blog.css?v=1">
    <link rel="icon" type="image/png" href="{up}images/favicon.png">
    <script type="application/ld+json">
{ld}
    </script>
</head>
<body>
    {header}

    <main class="article-section">
        <article class="article">
            <a class="article-back" href="../news.html">{'全部文章' if zh else 'All articles'}</a>
            <span class="post-tag">{post['tag']}</span>
            <h1>{post['title']}</h1>
            <div class="post-meta">{post['meta']}</div>
            <div class="post-body">
                {deeper(post['body'])}
            </div>
            <div class="post-cta">{deeper(post['cta'])}</div>
            <div class="post-related">
                <h2>{'继续阅读' if zh else 'Continue Reading'}</h2>
                <div class="post-related-links">
                    {fix_post_links(deeper(post['related']))}
                </div>
            </div>
        </article>
    </main>

    {footer}
    <script src="{up}app.js?v=8"></script>
</body>
</html>
"""


def link_card(card):
    """Turn an openPost() card into one with a real link."""
    pid = one(r"openPost\('([^']+)'\)", card, "card post id")
    href = f"blog/{slug_for(pid)}.html"
    card = re.sub(r'<div class="news-card" onclick="[^"]*">', '<div class="news-card">', card)
    card = re.sub(r"<h2>(.*?)</h2>", rf'<h2><a href="{href}">\1</a></h2>', card, flags=re.S)
    return re.sub(r'<a class="news-read-more" onclick="[^"]*">',
                  f'<a class="news-read-more" href="{href}" tabindex="-1" aria-hidden="true">', card)


def card_summary(card):
    return one(r"</h2>\s*<p>(.*?)</p>", card, "card summary")


def add_sitemap(paths):
    f = ROOT / "sitemap.xml"
    s = f.read_text("utf8")
    for path, modified in paths:
        if f"<loc>{SITE}{path}</loc>" not in s:
            s = s.replace("</urlset>", f"  <url>\n    <loc>{SITE}{path}</loc>\n    <lastmod>{modified}</lastmod>\n"
                                       "    <priority>0.6</priority>\n  </url>\n</urlset>")
    f.write_text(s, "utf8")


def write_page(folder, post, text):
    out = ROOT / folder / f"{slug_for(post['id'])}.html"
    if out.exists():
        sys.exit(f"{out.relative_to(ROOT)} already exists; nothing written")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, "utf8")
    print("wrote", out.relative_to(ROOT))



def add(draft):
    card, modal = ((Path(draft) / n).read_text("utf8") for n in ("card.html", "modal.html"))
    news = ROOT / "news.html"
    s = news.read_text("utf8")
    anchor = re.search(r"[^\n]*NEW-CARD-ANCHOR[^\n]*\n", s)
    if not anchor:
        sys.exit("news.html has no NEW-CARD-ANCHOR line")
    post = parse_modal(modal)
    for target in re.findall(r"openPost\('([^']+)'\)", post["related"]):
        if not (ROOT / "blog" / f"{slug_for(target)}.html").exists():
            sys.exit(f"Related post {target} is not published yet")
    write_page("blog", post, render(post, card_summary(card), "en", False))
    s = s[:anchor.end()] + link_card(card).rstrip("\n") + "\n" + s[anchor.end():]
    news.write_text(s, "utf8")
    add_sitemap([(f"blog/{slug_for(post['id'])}.html", iso_date(post["meta"]))])
    print("updated news.html and sitemap.xml")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "add":
        add(sys.argv[2])
    else:
        sys.exit(__doc__)
