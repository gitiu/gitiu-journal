"""Write fictional input for the journal renderer's offline style preview."""

import json
from datetime import UTC, datetime, timedelta, timezone
from email.utils import format_datetime
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

REPO = "gitiu/gitiu-journal"
LOCAL = timezone(timedelta(hours=8))
INDEX_FIELDS = ("labels", "postTitle", "postUrl", "createdDate", "dateLabelColor")
COLORS = {
    "文章": "#8d583d",
    "说说": "#426e61",
    "转载": "#496998",
    "link": "#8d583d",
    "about": "#426e61",
}

# Stable post URLs keep the design demos clickable. Dates exercise year groups.
POSTS = (
    (12, "小城手记：从书桌走到河边", ("文章",), "这是一篇用于本地预览的虚构长文。"),
    (1, "为周末留一张空白纸", ("文章",), "半页清单写得很慢，余下半页留给窗外的风。"),
    (17, "车票背面", ("说说",), "没有记下车次，只记下发车时的一声鸟鸣。"),
    (14, "一盏迟到的路灯", ("文章",), "从图书馆出来时，那盏灯还替街尾守着一小圈亮。"),
    (18, "没寄出的明信片", ("说说",), "地址写到一半，改成了今天的日期。"),
    (
        13,
        "巷口的书摊",
        ("文章", "转载"),
        "这是转载标签的虚构示例，用来检查同一篇文章有多个标签时的排版。",
    ),
    (11, "旧地图上的新桥", ("文章",), "画在蓝色圆珠笔旁的那道线，后来真的成了一座桥。"),
    (7, "四月第三场雨", ("说说",), "早上的雨声很轻，窗台上多了一道细细的水痕。"),
    (8, "石阶尽头的小窗", ("文章",), "木窗朝东开，清晨的太阳总比店主人早到。"),
    (6, "把椅子挪到门外", ("说说",), "午饭后晒了十分钟太阳，终于把那一章读完。"),
    (9, "雾散以后", ("文章",), "河面重新亮起来，倒影从两岸慢慢合在一起。"),
    (10, "夕阳落在瓦片上", ("说说",), "夕阳离开屋顶前，给院里的白墙留了一小块金色。"),
)

FRIENDS = (
    ("小岛信箱", "https://example.org/", "虚构友站示例，用于检查卡片和站点名称。"),
    ("慢慢走", "https://example.net/", "记下城里不着急的小事。"),
    ("纸上公园", "https://example.com/", "一张给陌生读者留着的长椅。"),
)

LONG_MARKDOWN = r"""## 河边的书桌

虚构的小城沿河摆了三张书桌。第一张迎着晨雾，第二张在柳树下，第三张没有椅子，
人们只好站着看一会儿，再把书页压在一枚光滑的石头下面。

> 风把屋里的一页纸翻到户外，刚好落在读者手边。

## 记下一段路

| 路段 | 距离 |
| --- | ---: |
| 书桌到桥头 | 150 米 |
| 桥头到河岸 | 210 米 |

这个短程序将两段路的距离加起来。

~~~python
segments = [150, 210]
distance = sum(segments)
print(f"今天走了 {distance} 米")
~~~

行走速度可写作 $v = s / t$。再看这里的一行独立公式。

$$
s = \sum_{i=1}^{n} d_i
$$

## 河岸相册

下面使用仓库中的站内图片测试灯箱。
"""

LONG_HTML = r"""<h2>河边的书桌</h2>
<p>虚构的小城沿河摆了三张书桌。第一张迎着晨雾，第二张在柳树下，第三张没有椅子，
人们只好站着看一会儿，再把书页压在一枚光滑的石头下面。</p>
<blockquote><p>风把屋里的一页纸翻到户外，刚好落在读者手边。</p></blockquote>
<h2>记下一段路</h2>
<table><thead><tr><th>路段</th><th>距离</th></tr></thead>
<tbody><tr><td>书桌到桥头</td><td>150 米</td></tr><tr><td>桥头到河岸</td><td>210 米</td></tr></tbody></table>
<p>这个短程序将两段路的距离加起来。</p>
<pre><code>segments = [150, 210]
distance = sum(segments)
print(f"今天走了 {distance} 米")</code></pre>
<p>行走速度可写作 <math-renderer>$v = s / t$</math-renderer>。再看这里的一行独立公式。</p>
<math-renderer>$$s = \sum_{i=1}^{n} d_i$$</math-renderer>
<h2>河岸相册</h2>
<p>下面使用仓库中的站内图片测试灯箱。</p>
"""


def write_json(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def long_article(project: Path) -> tuple[str, str]:
    images = sorted((project / "static" / "media").glob("*.jpg"))[:3]
    if len(images) < 2:
        raise ValueError(
            "The preview gallery needs two or more JPG files in static/media"
        )
    markdown, html = LONG_MARKDOWN, LONG_HTML
    for number, image in enumerate(images, 1):
        name = f"样片 {number}"
        markdown += f"\n![{name}](/media/{image.name})\n"
        html += f'<p><img src="/media/{escape(image.name)}" alt="{name}"></p>\n'
    return markdown, html


def friend_list() -> tuple[str, str]:
    markdown = "| 站名 | 介绍 |\n| --- | --- |\n"
    html = "<table><thead><tr><th>站名</th><th>介绍</th></tr></thead><tbody>"
    for title, url, description in FRIENDS:
        markdown += f"| [{title}]({url}) | {description} |\n"
        html += f'<tr><td><a href="{url}">{title}</a></td><td>{description}</td></tr>'
    rules = "带上站名、网址和一句介绍，就可以试试留言入口。"
    return (
        markdown + f"\n### 友链申请\n\n{rules}\n",
        html + f"</tbody></table><h3>友链申请</h3><p>{rules}</p>",
    )


def write_feed(path: Path, config: dict, entries: list[dict]) -> None:
    home = config["homeUrl"].rstrip("/")
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = config["title"]
    ET.SubElement(channel, "link").text = home
    ET.SubElement(channel, "description").text = config["subTitle"]
    for entry in reversed(entries):
        item = ET.SubElement(channel, "item")
        link = f"{home}/{entry['postUrl']}"
        ET.SubElement(item, "title").text = entry["postTitle"]
        ET.SubElement(item, "link").text = link
        ET.SubElement(item, "guid").text = link
        date = datetime.fromtimestamp(entry["createdAt"], UTC)
        ET.SubElement(item, "pubDate").text = format_datetime(date, usegmt=True)
        ET.SubElement(item, "description").text = entry["description"]
    ET.indent(rss)
    path.write_bytes(ET.tostring(rss, encoding="utf-8", xml_declaration=True) + b"\n")


def make_snapshot(project: Path, output: Path) -> None:
    """Create a new renderer snapshot from fictional content and local photos."""
    config = json.loads((project / "config.json").read_bytes())
    date_colors = config["yearColorList"]
    long_markdown, long_html = long_article(project)
    friend_markdown, friend_html = friend_list()
    docs, backup = output / "docs", output / "backup"
    output.mkdir(parents=True)
    docs.mkdir()
    backup.mkdir()

    posts, pages, metadata, rendering = {}, {}, {}, {}
    start = datetime(2024, 12, 28, 12, tzinfo=LOCAL)
    examples = (
        *POSTS,
        (
            None,
            "关于",
            ("about",),
            "这是样式预览中的虚构介绍。可以通过站内导航返回首页。",
        ),
        (None, "友链", ("link",), "友链下列地址是普通链接，访问此页时只显示站内图标。"),
    )
    for index, (post_number, title, labels, summary) in enumerate(examples):
        number = 101 + index
        label = labels[0]
        is_page = post_number is None
        route = f"{label}.html" if is_page else f"post/{post_number}.html"
        date = start + timedelta(days=43 * index)
        markdown = summary + "\n"
        html = f"<p>{escape(summary)}</p>\n"
        comments = []
        if index == 0:
            markdown += "\n" + long_markdown
            html += long_html
            comments = [
                {
                    "author": "示例读者",
                    "body": "喜欢这个虚构故事。\n这是用来预览留言换行的第二句。",
                    "date": date.isoformat(),
                }
            ]
        elif label == "link":
            markdown += "\n" + friend_markdown
            html += friend_html

        key = f"P{number}"
        info = {
            "labels": list(labels),
            "postTitle": title,
            "postUrl": route,
            "createdDate": date.date().isoformat(),
            "dateLabelColor": date_colors[date.year % len(date_colors)],
            "commentNum": len(comments),
            "description": summary,
        }
        group = pages if is_page else posts
        group[key] = {
            **info,
            "createdAt": int(date.timestamp()),
            "top": int(index == 0),
            "postSourceUrl": f"https://github.com/{REPO}/issues/{number}",
            "wordCount": len(markdown),
        }
        if not is_page:
            metadata[key] = info
        rendering[route] = {
            "number": number,
            "repo": REPO,
            "title": title,
            "html": html,
            "comments": comments,
            "description": summary,
        }
        (backup / f"preview-{number}.md").write_text(
            markdown, encoding="utf-8", newline="\n"
        )

    write_json(
        output / "blogBase.json",
        {"postListJson": posts, "singeListJson": pages, "labelColorDict": COLORS},
    )
    write_json(output / "render.json", rendering)
    write_json(docs / "gitiu-post-meta.json", {"labelColorDict": COLORS, **metadata})
    compact = {
        key: {name: posts[key][name] for name in INDEX_FIELDS}
        for key in reversed(posts)
    }
    write_json(docs / "postList.json", {**compact, "labelColorDict": COLORS})
    write_feed(docs / "rss.xml", config, list(posts.values()) + list(pages.values()))
    readme = f"# {config['title']}\n\n{config['subTitle']}\n\n本地样式预览，示例正文均为虚构。\n"
    (output / "README.md").write_text(readme, encoding="utf-8", newline="\n")
