"""Render the journal from a structured snapshot and local assets."""
import hashlib
import json
import re
from collections import Counter
from html import escape, unescape
from pathlib import Path
from string import Template
from urllib.parse import quote, urljoin, urlsplit

from latex2mathml import exceptions as tex
from latex2mathml.converter import convert
from rcssmin import cssmin
from rjsmin import jsmin

HERE = Path(__file__).resolve().parent
DEFAULT_BRAND = "/logos/gitiu-cat.svg"


def asset(name):
    text = (HERE / name).read_text(encoding="utf-8").strip()
    # Compact only template assets, never article code or user-supplied markup.
    if name.endswith(".css"):
        return cssmin(text)
    if name.endswith(".js"):
        return jsmin(text)
    return text


def template(name, **fields):
    source = (HERE / "templates" / name).read_text(encoding="utf-8")
    return Template(source).substitute(fields)


def brand(config):
    path = config.get("brandLogo", DEFAULT_BRAND)
    title = escape(config["title"])
    if path == "":
        return f'<span class="gitiu-brand-title">{title}</span>'
    if path != DEFAULT_BRAND:
        if not isinstance(path, str) or not path.startswith("/logos/"):
            raise ValueError("brandLogo must be empty or a site path under /logos/")
        if not re.fullmatch(r"/logos/[A-Za-z0-9_.-]+\.(?:svg|png|webp|jpe?g)", path):
            raise ValueError("Invalid brandLogo path")
        return f'<img class="gitiu-brand-logo" src="{escape(path)}" alt="{title}" width="120" height="36">'
    # The same paths work in both themes. Let CSS choose the colors before paint.
    logo = asset("../../static/logos/gitiu-cat.svg")
    logo = logo.replace('width="240" height="72"', 'class="gitiu-brand-logo" width="120" height="36"')
    return logo.replace("#30372f", "currentColor").replace("#f1e7d4", "var(--line)").replace("#ad7950", "var(--accent)")


def metadata(config, route, title, description=None):
    home = config["homeUrl"].rstrip("/")
    url = escape(f"{home}/{route}")
    image = escape(home + config.get("avatarUrl", "/logos/mark.svg"))
    page_type = "article" if route.startswith("post/") else "website"
    summary = escape(" ".join((description or config["subTitle"]).split())[:180])
    return f'''<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title, quote=False)}</title>
<meta name="description" content="{summary}">
<meta name="referrer" content="no-referrer">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{summary}">
<meta property="og:url" content="{url}">
<meta property="og:type" content="{page_type}">
<meta property="og:site_name" content="{escape(config["title"])}">
<meta property="og:image" content="{image}">
<link rel="canonical" href="{url}">
<link rel="icon" href="/logos/mark.svg">
<link rel="alternate" type="application/rss+xml" title="RSS" href="/rss.xml">'''


def archive(posts):
    counts = Counter(tag for post in posts for tag in post["labels"])
    filters = "".join(
        f'<button class="gitiu-control" data-label="{escape(tag)}" aria-pressed="{str(tag == "All").lower()}">'
        f'{"全部" if tag == "All" else escape(tag)} <small>{count}</small></button>'
        for tag, count in [("All", len(posts)), *counts.most_common()]
    )
    groups = {}
    for post in posts:
        date = escape(post["createdDate"])
        labels = escape(json.dumps(post["labels"], ensure_ascii=False))
        groups.setdefault(date[:4], []).append(
            f'<div class="lists" data-labels="{labels}"><a class="SideNav-item" href="/{escape(post["postUrl"].lstrip("/"))}">'
            f'<time datetime="{date}">{date[5:].replace("-", ".")}</time>'
            f'<span class="listTitle">{escape(post["postTitle"])}</span>'
            f'<small>{escape(" · ".join(post["labels"]))}</small></a></div>'
        )
    body = "".join(
        f'<section class="archive-group"><h2 class="gitiu-archive-year">{year}</h2><div>{"".join(rows)}</div></section>'
        for year, rows in groups.items()
    )
    return f'''
<form class="gitiu-archive-search" role="search">
<input type="search" name="q" aria-label="搜索文章标题" placeholder="搜索文章标题…">
<button class="gitiu-control primary" type="submit">搜索</button>
</form>
<div class="filters"><div id="taglabel">{filters}</div><span role="status">共 {len(posts)} 条记录</span></div>
<div class="SideNav">{body}</div><p class="notFind" hidden>没有找到匹配的文章，换个关键词试试。</p>'''


def friends(body, config):
    entries = []
    for row in re.findall(r'<tr>(.*?)</tr>', body, re.DOTALL):
        link = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', row)
        if link:
            entries.append((*link.groups(), re.findall(r'<td[^>]*>(.*?)</td>', row)[-1]))
    rules = re.search(r'<h3>[^<]*友链申请</h3>(.*)', body, re.DOTALL)
    stamps = re.findall(r'<svg .*?</svg>', asset("stamps.svg.txt"), re.DOTALL)
    home = config["homeUrl"].rstrip("/")
    home_host = (urlsplit(home).hostname or "").removeprefix("www.")
    cards = []
    for url, name, desc in entries:
        site = urlsplit(unescape(url))
        if site.scheme not in ("https", "http") or not site.hostname or site.hostname.removeprefix("www.") == home_host:
            continue
        stamp = stamps[len(cards) % len(stamps)]
        cards.append(f'''<a class="friend-card" href="{url}" rel="nofollow noopener noreferrer" target="_blank">
<span class="friend-emblem">{stamp}</span>
<span class="address"><strong>{name}</strong><small>{desc}</small><small>{escape(site.hostname)}</small></span>
<span class="visit" aria-hidden="true">↗</span></a>''')
    if not cards or not rules:
        return body
    own_url = escape(home)
    details = rules[1].replace(f"[{own_url}]({own_url})", own_url + "/")
    return f'''<div class="friend-grid">{"".join(cards)}</div>
<div class="exchange"><details class="friend-application"><summary>交换友链</summary>
<div class="friend-rules">{details}</div></details>
<button class="gitiu-control" id="copy-site">复制本站信息</button></div>'''


def friend_script(config):
    home = config["homeUrl"].rstrip("/") + "/"
    fields = {
        "name": config["title"],
        "url": home,
        "avatar": urljoin(home, config.get("avatarUrl", "/logos/mark.svg")),
        "desc": config["subTitle"],
    }
    custom = config.get("friendCard", {})
    if not isinstance(custom, dict):
        raise TypeError("friendCard must be an object")
    fields.update({key: custom[key] for key in fields if key in custom})
    if not all(isinstance(value, str) for value in fields.values()):
        raise ValueError("friendCard fields must be strings")
    text = "\n".join(f"{key}: {value}" for key, value in fields.items())
    # Encode JavaScript string delimiters and keep text from closing the HTML script.
    literal = json.dumps(text, ensure_ascii=False).translate(
        {ord("<"): r"\u003c", 0x2028: r"\u2028", 0x2029: r"\u2029"}
    )
    return asset("friends.js").replace("__FRIEND_CARD_TEXT__", literal)


def formula(match):
    # GitHub includes a transient run ID. Typeset the source locally at build time.
    text = unescape(match[1]).strip()
    display = text.startswith("$$") and text.endswith("$$")
    delimiter = "$$" if display else "$"
    source = text.removeprefix(delimiter).removesuffix(delimiter).strip()
    if not source:
        return escape(text)
    try:
        return convert(source, display="block" if display else "inline")
    except (
        tex.NumeratorNotFoundError, tex.DenominatorNotFoundError, tex.ExtraLeftOrMissingRightError,
        tex.MissingSuperScriptOrSubscriptError, tex.DoubleSubscriptsError, tex.DoubleSuperscriptsError,
        tex.NoAvailableTokensError, tex.InvalidStyleForGenfracError, tex.MissingEndError,
        tex.InvalidAlignmentError, tex.InvalidWidthError, tex.LimitsMustFollowMathOperatorError,
        ValueError, IndexError, KeyError, RecursionError,
    ):
        # Keep unsupported TeX readable, including its original delimiters.
        return escape(text)


def discussion(entry, kind, config):
    repo = escape(config["repository"])
    issue = entry["number"]
    label = "留言 / 申请友链" if kind == "link" else "评论"
    replies = []
    for comment in entry["comments"]:
        author = escape(comment["author"])
        body = "<br>".join(escape(line) for line in comment["body"].splitlines())
        replies.append(f'<blockquote><strong>{author}</strong><p>{body}</p></blockquote>')
    return f'''<div class="discussion"><button id="cmButton" class="gitiu-control" data-repo="{repo}" data-issue="{issue}" aria-expanded="false" aria-controls="comments">{label}</button>
<a href="https://github.com/{repo}/issues/{issue}" target="_blank" rel="noopener noreferrer">去 GitHub 留言 ↗</a></div>
<div role="status" id="comment-status"></div>
<div id="comments" class="markdown-body" hidden>{"".join(replies)}</div>'''


def reading(entry, kind, post, scripts, styles, config):
    body = re.sub(r"<math-renderer\b[^>]*>(.*?)</math-renderer>", formula, entry["html"], flags=re.DOTALL)
    extras = ""
    tools = ""
    if kind == "link":
        body = friends(body, config)
        scripts.append(friend_script(config))
        styles.append(asset("friends.css"))
    if '<img ' in body:
        styles.append(asset("viewer.css"))
        scripts.append(asset("photos.js"))
        extras += '<script defer src="/plugins/lightbox.js?v=20261214"></script>'
    if '<pre' in body:
        scripts.append(asset("copy.js"))
    if kind == "post" and re.search(r'<h[1-6]\b', body):
        scripts.append(asset("toc.js"))
        tools = '''<div class="contents"><button class="gitiu-control toc-icon" aria-expanded="false"
aria-label="文章目录" aria-controls="chapters">目录</button><nav id="chapters" hidden></nav></div>'''
    comments = discussion(entry, kind, config)
    info = ""
    if post:
        tags = "".join(f'<a href="/tag.html#{quote(tag, safe="")}">{escape(tag)}</a>' for tag in post["labels"])
        info = f'<div class="byline"><time>{escape(post["createdDate"])}</time>{tags}</div>'
    scripts.append(asset("reading.js"))
    styles.append(asset("reading.css"))
    return f'''{info}{tools}<div class="markdown-body" id="postBody">{body}</div><!--end-post-->
{comments}{extras}'''


def copyright_footer(config):
    title = escape(config["title"], quote=False)
    return f'<footer id="footer"><div id="footer1">Copyright © <span id="copyrightYear"></span> <a href="/">{title}</a></div></footer>'


def render(path, kind, posts, timeline, bootstrap, config, entry=None):
    scripts = [asset("../home/home.js")]
    styles = [asset("base.css"), asset("journal.css"), asset("heading.css")]
    headings = {"tag": ("文章归档", "Archive"), "talk": ("说说", "Notes"),
                "link": ("友链", "Friends"), "about": ("关于", "About")}
    post = next((p for p in posts if p["postUrl"].lstrip("/") == "post/" + path.name), None)
    if kind in headings:
        title, caption = headings[kind]
    else:
        title = escape(entry["title"], quote=False)
        caption = "Note" if post and "说说" in post["labels"] else "Journal"
    if kind == "tag":
        content = archive(posts)
        scripts.append(asset("archive.js"))
        styles.append(asset("archive.css"))
    elif kind == "talk":
        content = timeline
        styles.append(asset("talk.css"))
    else:
        content = reading(entry, kind, post, scripts, styles, config)
    route = "post/" + path.name if kind == "post" else path.name
    head = metadata(config, route, entry["title"] if entry else title, entry["description"] if entry else None)
    links = []
    for slug, label in [("tag","归档"), ("talk","说说"), ("link","友链"), ("about","关于")]:
        active = ' aria-current="page"' if kind == slug else ''
        links.append(f'<a href="/{slug}.html"{active}>{label}</a>')
    illustration = asset("postmark.svg" if kind == "link" else "ridge.svg")
    page_class = "gitiu-post-page " if kind in ("about", "link") else ""

    html = template(
        "page.html",
        metadata=head,
        styles="\n".join(styles),
        page_class=page_class,
        kind=kind,
        brand=brand(config),
        nav_links="".join(links),
        theme=asset("theme.html"),
        caption=caption,
        title=title,
        illustration=illustration,
        content=content,
        footer=copyright_footer(config),
        scripts="\n".join(scripts),
    )
    path.write_text(bootstrap(html), encoding="utf-8")



def build_cache(docs):
    routes = ["/", "/tag.html", "/talk.html", "/link.html", "/about.html", "/pages/talk.html"]
    routes += ["/" + p.name for p in sorted(docs.glob("page[0-9]*.html"))]
    routes += ["/post/" + p.name for p in sorted((docs / "post").glob("*.html"))]
    assets = ["/journal-nav.js", "/logos/mark.svg", "/plugins/lightbox.js?v=20261214"]
    assets += ["/logos/" + p.name for p in sorted((docs / "logos").glob("gitiu-*.svg"))]
    worker = asset("worker.js")
    digest = hashlib.sha256(worker.encode())
    for url in routes + assets:
        path = docs / (url.lstrip("/").split("?")[0] or "index.html")
        digest.update(url.encode())
        digest.update(path.read_bytes())
    worker = worker.replace("__REVISION__", digest.hexdigest()[:16])
    worker = worker.replace("__PAGES__", json.dumps(routes)).replace("__ASSETS__", json.dumps(assets))
    (docs / "journal-sw.js").write_text(worker + "\n", encoding="utf-8")
