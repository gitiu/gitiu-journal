"""Render a complete local site from the engine's staging directory."""
import base64
import hashlib
import json
import re
import shutil
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

from journal import pages as journal

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def ordered_posts(base):
    return sorted(base["postListJson"].values(),
                  key=lambda item: (item["top"], item["createdAt"]), reverse=True)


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
    metadata = journal.metadata(config, page.name if index else "", config["title"])
    articles = [post for post in page_posts if "说说" not in post.get("labels", [])][:4]
    talk = next((post for post in posts if "说说" in post.get("labels", [])), posts[0])
    article_count = sum("文章" in post.get("labels", []) for post in posts)
    notes = sum("说说" in post.get("labels", []) for post in posts)
    timeline = ""
    try:
        start = datetime.strptime(config.get("startSite", "10/24/2019"), "%m/%d/%Y")
        timeline = f'<time class="since" datetime="{start.date()}" title="始于 {start:%Y.%m.%d}">相伴 <b id="days">{(datetime.now(timezone(timedelta(hours=8))).date()-start.date()).days}</b> 天</time>'
    except ValueError:
        pass

    def asset(name):
        return journal.asset("../home/" + name)

    headline = escape(config["subTitle"])
    # The drawing represents this exact phrase. Keep the actual heading readable
    # by assistive technology and fall back to plain text for any future slogan.
    if headline == "我的生活际遇！":
        drawing = asset("autograph.svg").replace("\n", "")
        headline = f'<span class="slogan-text">{headline}</span>{drawing}'

    html = journal.template(
        "home.html",
        metadata=metadata,
        base_css=journal.asset("base.css"),
        journal_css=journal.asset("journal.css"),
        home_css=asset("home.css"),
        brand=journal.brand(config),
        theme=journal.asset("theme.html"),
        headline=headline,
        article_count=article_count,
        note_count=notes,
        timeline=timeline,
        landscape=asset("lake.svg"),
        section_title="最近更新" if not index else "往期文章",
        post_items="".join(post_item(post) for post in articles),
        latest_note=escape(quote_from(talk)),
        latest_note_date=escape(talk.get("createdDate", "")),
        footer=journal.copyright_footer(config),
        home_script=asset("home.js"),
        days_script=asset("days.js"),
        motion_script=asset("motion.js"),
    )
    page.write_text(inject_theme_bootstrap(html), encoding="utf-8")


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


def inject_theme_bootstrap(text):
    # Match the user's theme before any blocking stylesheet or body paint.
    bootstrap = """<!-- gitiu-theme-start -->
<script>(function(){var r=document.documentElement,m='light';try{m=localStorage.getItem('gitiu_theme')||'light'}catch(e){}if(!['light','dark','auto'].includes(m))m='light';r.setAttribute('data-color-mode',m);r.setAttribute('data-gitiu-system-dark',String(matchMedia('(prefers-color-scheme: dark)').matches));})();</script>
<style id="gitiu-first-paint">html{background-color:#f6f5f1;color:#30332e;color-scheme:light}html[data-color-mode="dark"]{background-color:#1c1e22;color:#dedfe3;color-scheme:dark}@media(prefers-color-scheme:dark){html[data-color-mode="auto"]{background-color:#1c1e22;color:#dedfe3;color-scheme:dark}}</style>
<!-- gitiu-theme-end -->
"""
    charset = '<meta charset="utf-8">'
    # Only the theme bootstrap and the bundled template script run inline.
    # Never grant permissions to scripts in article or comment content.
    header = bootstrap.split("<script>", 1)[1].split("</script>", 1)[0]
    bundle = text.rsplit("<script", 1)[1].split(">", 1)[1].split("</script>", 1)[0]
    hashes = " ".join(
        "'sha256-" + base64.b64encode(hashlib.sha256(code.encode()).digest()).decode() + "'"
        for code in (header, bundle)
    )
    policy = (
        f"script-src 'self' {hashes}; connect-src 'self'; worker-src 'self'; "
        "object-src 'none'; base-uri 'none'; frame-src 'none'; form-action 'self'"
    )
    guard = f'<meta http-equiv="Content-Security-Policy" content="{policy}">'
    return text.replace(charset, charset + "\n" + guard + "\n" + bootstrap, 1)


def copy_assets():
    static = ROOT / "static"
    for directory in ("logos", "media", "pages"):
        if (static / directory).is_dir():
            shutil.copytree(static / directory, DOCS / directory, dirs_exist_ok=True)
    demos = ("gitiu-demos.css", "gitiu-demos.js")
    present = tuple(name for name in demos if (static / name).is_file())
    if present and present != demos:
        raise ValueError("Include both demo assets or omit both")
    for name in ("cat.svg", "journal-nav.js", "plugins/lightbox.js", *present):
        target = DOCS / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(static / name, target)
    # The original preview URLs are available with and without the /pages prefix.
    for page in (static / "pages").glob("*.html"):
        shutil.copyfile(page, DOCS / page.name)


def redirect_unused_paths(entries):
    # A few migrated Issue URLs were shared before the original paths were restored.
    # Keep those shortcuts only when they cannot shadow a reserved permalink.
    mapping = read_json(ROOT / "publication.json")
    reserved = {item["path"] for item in mapping.values()}
    for number, item in mapping.items():
        route = item["path"]
        source = f"post/{number}.html"
        if route not in entries or not route.startswith("post/") or source in reserved or source in entries:
            continue
        dest = escape("/" + route)
        title = escape(entries[route]["title"])
        (DOCS / source).write_text(
            '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            f'<title>{title}</title><meta http-equiv="refresh" content="0;url={dest}">'
            f'<link rel="canonical" href="{dest}"></head><body><a href="{dest}">{title}</a></body></html>\n',
            encoding="utf-8",
        )


def main():
    config = read_json(ROOT / "config.json")
    posts = ordered_posts(read_json(ROOT / "blogBase.json"))
    entries = read_json(ROOT / "render.json")
    copy_assets()
    page_size = config["onePageListNum"]
    for index, start in enumerate(range(0, len(posts), page_size)):
        page = DOCS / (f"page{index + 1}.html" if index else "index.html")
        render_home(page, config, posts, posts[start:start + page_size], index)
    timeline = talk_content(posts)
    for route in ("tag.html", "talk.html", "pages/talk.html"):
        page = DOCS / route
        page.parent.mkdir(parents=True, exist_ok=True)
        journal.render(page, page.stem, posts, timeline, inject_theme_bootstrap, config)
    (DOCS / "post").mkdir(exist_ok=True)
    for route, entry in entries.items():
        page = DOCS / route
        kind = "post" if route.startswith("post/") else page.stem
        journal.render(page, kind, posts, timeline, inject_theme_bootstrap, config, entry)
    redirect_unused_paths(entries)
    journal.build_cache(DOCS)


if __name__ == "__main__":
    main()
