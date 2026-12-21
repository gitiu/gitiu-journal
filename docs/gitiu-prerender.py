import json
import re
from datetime import datetime
from html import escape
from pathlib import Path
import sys


BENTO_VERSION = "20260910m"
ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

sys.path.insert(0, str(ROOT / "tools"))
from journal import pages as journal


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def ordered_posts(meta):
    posts = [item for key, item in meta.items() if key != "labelColorDict" and isinstance(item, dict)]
    return sorted(posts, key=lambda item: item.get("createdDate", ""), reverse=True)


def normalize_whitespace(value):
    return re.sub(r"\s+", " ", value or "").strip()


def strip_markdown(value):
    value = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", value or "")
    value = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"https?://\S+", "", value)
    value = re.sub(r"[#>*_`~-]", "", value)
    value = re.sub(r"^\d+\.\s*", "", value, flags=re.MULTILINE)
    return normalize_whitespace(value)


def summarize(post, max_length=34):
    labels = post.get("labels", [])
    cleaned = strip_markdown(post.get("description", ""))
    fallback = "短句、生活瞬间和一些当时的心情。" if "说说" in labels else "文章、照片和一段值得留下的时间。"
    if not cleaned:
        return fallback
    return cleaned[:max_length] + "..." if len(cleaned) > max_length else cleaned


def quote_from(post):
    lines = [
        normalize_whitespace(re.sub(r"https?://\S+", "", line))
        for line in (post.get("description") or "").splitlines()
    ]
    lines = [line for line in lines if line]
    preferred = next((line for line in lines if "夕阳" in line), None) or (lines[1] if len(lines) > 1 else "") or (lines[0] if lines else "") or post.get("postTitle", "")
    return preferred[:24] + "..." if len(preferred) > 24 else preferred


def label_kind(text):
    if text == "说说":
        return "talk"
    if text == "转载":
        return "repost"
    if text == "文章":
        return "article"
    return "neutral"


def label(text, kind):
    return f'<span class="gitiu-label-{kind}">{escape(str(text))}</span>'


def post_meta(post):
    parts = []
    if post.get("commentNum"):
        parts.append(label(post["commentNum"], "count"))
    parts.extend(label(item, label_kind(item)) for item in post.get("labels", []))
    if post.get("createdDate"):
        parts.append(label(post["createdDate"], "date"))
    return '<div class="gitiu-post-meta">' + "".join(parts) + "</div>"


def post_item(post):
    title = escape(post.get("postTitle", ""))
    desc = escape(summarize(post))
    href = escape(post.get("postUrl", "#"))
    return f'''
      <a class="gitiu-post-item" href="{href}">
        <div>
          <h2>{title}</h2>
          <p>{desc}</p>
        </div>
        {post_meta(post)}
      </a>'''


def render_home(page, config, posts, page_posts, index):
    source = page.read_text(encoding="utf-8")
    head = source.split("</head>", 1)[0]
    metadata = re.findall(r'<meta\b[^>]*>|<title>.*?</title>|<link\b[^>]*rel=["\'](?:icon|canonical|alternate)["\'][^>]*>', head, re.I)
    metadata = "\n".join(metadata)
    articles = [post for post in page_posts if "说说" not in post.get("labels", [])][:6]
    talk = next((post for post in posts if "说说" in post.get("labels", [])), posts[0] if posts else {})
    article_count = sum("文章" in post.get("labels", []) for post in posts)
    notes = sum("说说" in post.get("labels", []) for post in posts)
    cards = "".join(f'''<a class="entry" href="{escape(post.get("postUrl", "#"))}"><div class="entry-index">{i+1:02d}</div><div class="entry-main"><h2>{escape(post.get("postTitle", "未命名"))}</h2><p>{escape(summarize(post, 72))}</p></div><time>{escape(post.get("createdDate", ""))}</time></a>''' for i, post in enumerate(articles))
    quote = escape(quote_from(talk))
    html = f'''<!doctype html><html lang="zh-CN"><head>{metadata}<meta name="theme-color" content="#101827"><style>
:root{{--ink:#111827;--muted:#667085;--line:#d9dee8;--paper:#fff;--wash:#f3f6fb;--blue:#2563eb;--blue-dark:#183b8c;--lime:#d8ff54;--serif:Georgia,"Songti SC",serif}}*{{box-sizing:border-box}}html{{background:var(--wash)}}body{{margin:0;color:var(--ink);font:15px/1.7 Inter,"PingFang SC","Microsoft YaHei",sans-serif}}a{{color:inherit;text-decoration:none}}.shell{{max-width:1240px;margin:auto;padding:28px 34px 70px}}.top{{display:flex;align-items:center;justify-content:space-between;margin-bottom:58px}}.brand{{font-size:18px;font-weight:800;letter-spacing:.08em}}.brand i{{display:inline-block;width:11px;height:11px;background:var(--blue);border-radius:50%;margin-right:9px}}nav{{display:flex;gap:26px;color:var(--muted);font-size:13px}}nav a:hover{{color:var(--blue)}}.hero{{display:grid;grid-template-columns:1.2fr .8fr;gap:30px;align-items:stretch;margin-bottom:34px}}.hero-copy{{background:var(--blue-dark);color:#fff;border-radius:22px;padding:clamp(34px,6vw,80px);min-height:365px;display:flex;flex-direction:column;justify-content:space-between;overflow:hidden;position:relative}}.hero-copy:after{{content:"";position:absolute;width:280px;height:280px;border:1px solid rgba(255,255,255,.2);border-radius:50%;right:-70px;bottom:-80px;box-shadow:0 0 0 30px rgba(255,255,255,.06),0 0 0 60px rgba(255,255,255,.04)}}.eyebrow{{font-size:12px;letter-spacing:.18em;text-transform:uppercase;color:#b9c9f7}}h1{{font:700 clamp(44px,7vw,88px)/.95 var(--serif);letter-spacing:-.06em;margin:22px 0 16px;max-width:620px}}.hero-copy p{{max-width:430px;color:#d4def8;font-size:16px;margin:0}}.hero-stat{{display:flex;gap:28px;margin-top:36px;position:relative;z-index:1}}.hero-stat b{{display:block;color:var(--lime);font-size:28px;line-height:1}}.hero-stat span{{font-size:12px;color:#b9c9f7}}.hero-note{{background:var(--lime);border-radius:22px;padding:30px;display:flex;flex-direction:column;justify-content:space-between;min-height:365px;transform:rotate(1.5deg)}}.note-mark{{font-size:54px;line-height:1;color:var(--blue-dark)}}.note-label{{font-size:12px;text-transform:uppercase;letter-spacing:.15em;color:#52620d}}.note-text{{font:28px/1.3 var(--serif);max-width:300px;color:#182300}}.note-date{{font-size:12px;color:#52620d}}.section-head{{display:flex;align-items:baseline;justify-content:space-between;margin:54px 0 12px;border-bottom:2px solid var(--ink);padding-bottom:12px}}.section-head h2{{font-size:20px;margin:0}}.section-head a{{font-size:12px;color:var(--blue)}}.entry{{display:grid;grid-template-columns:54px 1fr 100px;gap:18px;align-items:start;padding:24px 0;border-bottom:1px solid var(--line);transition:padding .2s,background .2s}}.entry:hover{{padding-left:14px;padding-right:14px;background:#fff;border-radius:10px}}.entry-index{{font:14px/1.4 monospace;color:var(--blue)}}.entry h2{{font:600 23px/1.25 var(--serif);margin:0 0 7px}}.entry p{{margin:0;color:var(--muted);font-size:14px}}.entry time{{font:12px;color:var(--muted);text-align:right;padding-top:3px}}.footer{{display:flex;justify-content:space-between;color:var(--muted);font-size:12px;margin-top:60px;padding-top:18px;border-top:1px solid var(--line)}}@media(max-width:760px){{.shell{{padding:20px 18px 44px}}.top{{margin-bottom:34px}}nav{{gap:13px}}.hero{{grid-template-columns:1fr}}.hero-copy,.hero-note{{min-height:300px}}.hero-note{{transform:none}}h1{{font-size:54px}}.entry{{grid-template-columns:36px 1fr;gap:10px}}.entry time{{grid-column:2;text-align:left}}.entry h2{{font-size:20px}}.footer{{display:block}}.footer span{{display:block;margin-top:8px}}}}
</style></head><body><div class="shell"><header class="top"><a class="brand" href="/"><i></i>GITIU / JOURNAL</a><nav><a href="/tag.html">文章</a><a href="/talk.html">动态</a><a href="/link.html">链接</a><a href="/about.html">关于</a></nav></header><main><section class="hero"><div class="hero-copy"><div><div class="eyebrow">个人记录 · 2026</div><h1>把生活<br>写下来。</h1><p>这里放一些文章、片段和仍在路上的想法。没有模板，只有我愿意留下的东西。</p></div><div class="hero-stat"><div><b>{article_count}</b><span>篇文章</span></div><div><b>{notes}</b><span>条动态</span></div><div><b>{len(posts)}</b><span>份记录</span></div></div></div><aside class="hero-note"><div><div class="note-mark">“</div><div class="note-label">LATEST NOTE</div></div><div class="note-text">{quote}</div><div class="note-date">{escape(talk.get("createdDate", ""))} · 继续记录</div></aside></section><div class="section-head"><h2>最近写下的</h2><a href="/tag.html#文章">查看全部 →</a></div><section class="entries">{cards}</section></main><footer class="footer"><span>GITIU / JOURNAL</span><span>持续记录，保持好奇。</span></footer></div></body></html>'''
    page.write_text(html, encoding="utf-8")
def talk_item(post):
    date = post.get("createdDate", "")
    month_day = date[5:].replace("-", ".") or "—"
    return f'''
      <a class="gitiu-talk-item" href="/{escape(post["postUrl"].lstrip("/"))}">
        <time class="gitiu-talk-date" datetime="{escape(date)}">{escape(month_day)}</time>
        <div class="gitiu-talk-body">
          <h3>{escape(post.get("postTitle", "未命名说说"))}</h3>
          <p>{escape(summarize(post, 110))}</p>
        </div>
        <span class="gitiu-talk-arrow" aria-hidden="true">↗</span>
      </a>'''


def talk_content(posts):
    talks = [post for post in posts if "说说" in post.get("labels", [])]
    years = {}
    for post in talks:
        years.setdefault(post.get("createdDate", "")[:4] or "未注明年份", []).append(post)
    groups = "".join(
        f'<section class="gitiu-talk-year"><h2 class="gitiu-year-heading">{escape(year)}<span>{len(items)} 条记录</span></h2>'
        f'<div class="gitiu-talk-list">{"".join(talk_item(post) for post in items)}</div></section>'
        for year, items in years.items()
    )
    return groups


def inject_theme_bootstrap(text, *, home=False):
    # Resolve stored/system theme before any blocking stylesheet or body paint.
    if not home and "gitiu-bento.css" not in text:
        return text
    text = re.sub(r"\s*<!-- gitiu-theme-start -->.*?<!-- gitiu-theme-end -->\s*", "", text, flags=re.DOTALL)
    bootstrap = """<!-- gitiu-theme-start -->
<script>(function(){var r=document.documentElement,m='light';try{m=localStorage.getItem('gitiu_theme')||'light'}catch(e){}if(!['light','dark','auto'].includes(m))m='light';r.setAttribute('data-color-mode',m);r.setAttribute('data-gitiu-system-dark',String(matchMedia('(prefers-color-scheme: dark)').matches));})();</script>
<style id="gitiu-first-paint">html{background-color:#f6f5f1;color:#30332e;color-scheme:light}html[data-color-mode="dark"]{background-color:#1c1e22;color:#dedfe3;color-scheme:dark}@media(prefers-color-scheme:dark){html[data-color-mode="auto"]{background-color:#1c1e22;color:#dedfe3;color-scheme:dark}}</style>
<!-- gitiu-theme-end -->
"""
    # Keep the encoding declaration ahead of the inline bootstrap.
    head = re.search(r"<head[^>]*>", text, re.IGNORECASE)
    if not head:
        return text
    charset = re.search(r"<meta[^>]*(?:charset|http-equiv=[\"']content-type)[^>]*>", text[head.end():], re.IGNORECASE)
    pos = head.end() + charset.end() if charset else head.end()
    if home:
        text = text.replace('rel="icon" href="/cat.svg"', 'rel="icon" href="/logos/mark.svg"')
    return text[:pos] + "\n" + bootstrap + text[pos:]


def update_asset_versions(text):
    text = re.sub(r"gitiu-bento\.(css|js)\?v=[A-Za-z0-9_-]+", rf"gitiu-bento.\1?v={BENTO_VERSION}", text)
    return re.sub(r"/plugins/lightbox\.js(?:\?v=[A-Za-z0-9_-]+)?", f"/plugins/lightbox.js?v={BENTO_VERSION}", text)


def update_versions_everywhere():
    for base in [DOCS, ROOT / "static"]:
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in {".html", ".js", ".css"}:
                continue
            text = path.read_text(encoding="utf-8")
            updated = update_asset_versions(text)
            if path.suffix.lower() == ".html":
                updated = inject_theme_bootstrap(updated)
            if updated != text:
                path.write_text(updated, encoding="utf-8")
    for rel in ["config.json", "blogBase.json"]:
        path = ROOT / rel
        if path.exists():
            text = path.read_text(encoding="utf-8")
            updated = update_asset_versions(text)
            if updated != text:
                path.write_text(updated, encoding="utf-8")


def main():
    config = read_json(ROOT / "config.json")
    meta = read_json(DOCS / "gitiu-post-meta.json")
    posts = ordered_posts(meta)
    page_size = int(config.get("onePageListNum", 10))
    pages = [DOCS / "index.html"] + sorted(DOCS.glob("page[0-9]*.html"), key=lambda page: int(page.stem[4:]))
    for index, page in enumerate(pages):
        page_posts = posts[index * page_size : (index + 1) * page_size]
        if page_posts:
            render_home(page, config, posts, page_posts, index)
    timeline = talk_content(posts)
    for page in [DOCS / "talk.html", DOCS / "pages" / "talk.html", ROOT / "static" / "pages" / "talk.html"]:
        if page.exists():
            journal.render(page, "talk", posts, timeline, inject_theme_bootstrap)
    for kind in ["link", "about", "tag"]:
        page = DOCS / f"{kind}.html"
        if page.exists():
            journal.render(page, kind, posts, timeline, inject_theme_bootstrap)
    for page in sorted((DOCS / "post").glob("*.html")):
        journal.render(page, "post", posts, timeline, inject_theme_bootstrap)
    update_versions_everywhere()
    journal.build_cache(DOCS)


if __name__ == "__main__":
    main()


