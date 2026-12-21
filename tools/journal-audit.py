"""Check the staged journal after prerendering, without a browser or network."""
import json
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
LOCAL = timezone(timedelta(hours=8))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


class Page(HTMLParser):
    def __init__(self, name, site, canonical_route=None):
        super().__init__()
        self.name = name
        self.url = site + name
        origin = urlsplit(site)
        self.origin = (origin.scheme, origin.netloc)
        self.canonicals = []
        self.share_types = []
        self.share_images = []
        self.entries = []
        self.archive_path = None
        self.images = []
        self.scripts = []
        self.buttons = []
        self.discussion_links = []
        self.comment_lists = 0
        self.comment_count = 0
        self.divs = []
        self.dates = []
        self.in_byline_date = False
        self.feed((DOCS / name).read_text(encoding="utf-8"))
        self.close()
        canonical = site + (name if canonical_route is None else canonical_route)
        require(self.canonicals == [canonical], f"{name}: expected one canonical link to {canonical}")
        expected_type = "article" if name.startswith("post/") else "website"
        require(self.share_types == [expected_type], f"{name}: missing share type")
        require(len(self.share_images) == 1, f"{name}: expected one share image")
        image = self.local_target(self.share_images[0])
        require(image and image.is_file(), f"{name}: expected a local share image")

    def local_target(self, href):
        target = urlsplit(urljoin(self.url, href))
        if (target.scheme, target.netloc) != self.origin:
            return None
        path = (DOCS / unquote(target.path).lstrip("/")).resolve()
        require(path.is_relative_to(DOCS) and path.exists(), f"{self.name}: broken link {href}")
        return path

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        ident = attrs.get("id")
        if tag == "div":
            self.divs.append((ident, classes))
            if ident == "comments":
                self.comment_lists += 1
                require("hidden" in attrs, f"{self.name}: comments initially expanded")
        elif tag == "meta":
            if attrs.get("property") == "og:image":
                self.share_images.append(attrs.get("content", ""))
            elif attrs.get("property") == "og:type":
                self.share_types.append(attrs.get("content", ""))
        elif tag == "link":
            relations = attrs.get("rel", "").lower().split()
            require("stylesheet" not in relations, f"{self.name}: blocking stylesheet")
            if "canonical" in relations:
                self.canonicals.append(attrs.get("href"))
        elif tag == "script" and "src" in attrs:
            src = attrs["src"] or ""
            script = self.local_target(src)
            require(src and "\\" not in src and script and script.is_file(),
                    f"{self.name}: expected a local script")
            require("gitiu-bento" not in src, f"{self.name}: duplicate layout script")
            self.scripts.append(script.name)
        elif tag == "a" and attrs.get("href"):
            href = attrs["href"]
            target = self.local_target(href)
            if "SideNav-item" in classes:
                require(target, f"{self.name}: external archive entry")
                self.archive_path = target.relative_to(DOCS).as_posix()
                self.entries.append((self.archive_path, ""))
            if any("discussion" in names for _, names in self.divs):
                self.discussion_links.append(href)
        elif tag == "button" and ident == "cmButton":
            self.buttons.append((attrs.get("data-repo"), attrs.get("data-issue")))
        elif tag == "blockquote" and any(key == "comments" for key, _ in self.divs):
            self.comment_count += 1
        elif tag == "time" and self.archive_path:
            self.entries[-1] = (self.archive_path, attrs.get("datetime", ""))
        elif tag == "time" and any("byline" in names for _, names in self.divs):
            self.in_byline_date = True
        elif tag == "img":
            if "gitiu-brand-logo" in classes:
                logo = self.local_target(attrs.get("src", ""))
                require(logo and logo.is_file(), f"{self.name}: expected a local brand logo")
            else:
                self.images.append(attrs)

    def handle_endtag(self, tag):
        if tag == "div" and self.divs:
            self.divs.pop()
        elif tag == "a":
            self.archive_path = None
        elif tag == "time":
            self.in_byline_date = False

    def handle_data(self, data):
        if self.in_byline_date and data.strip():
            self.dates.append(data.strip())

    def check_entry(self, number, entry, repo):
        source = f"https://github.com/{repo}/issues/{number}"
        require(entry["postSourceUrl"] == source and self.discussion_links == [source],
                f"{self.name}: wrong GitHub link for Issue #{number}")
        require(self.buttons == [(repo, number)], f"{self.name}: wrong comment button")
        require(self.comment_lists == 1 and self.comment_count == entry["commentNum"],
                f"{self.name}: expected {entry['commentNum']} static comments, got {self.comment_count}")
        if self.name.startswith("post/"):
            require(self.dates == [entry["createdDate"]], f"{self.name}: wrong publication date")
            require(bool(self.images) == ("lightbox.js" in self.scripts), f"{self.name}: lightbox mismatch")
            for image in self.images:
                if "srcset" in image:
                    require(all(image.get(k) for k in ("width", "height", "sizes")),
                            f"{self.name}: missing responsive image attributes")


def check_feed(entries, site):
    rss = ElementTree.parse(DOCS / "rss.xml").getroot()
    require(rss.tag == "rss" and rss.get("version") == "2.0", "Expected RSS 2.0")
    expected = {site + entry["postUrl"]: entry for entry in entries.values()}
    require(len(expected) == len(entries), "Multiple Issues share a publication URL")
    for item in rss.findall("./channel/item"):
        url = item.findtext("link")
        require(url in expected, f"RSS: duplicate or unexpected link {url}")
        entry = expected.pop(url)
        require(item.findtext("title") == entry["postTitle"], f"RSS: wrong title for {url}")
        published = parsedate_to_datetime(item.findtext("pubDate", ""))
        require(published.tzinfo and published.timestamp() == entry["createdAt"],
                f"RSS: wrong publication date for {url}")
    require(not expected, f"RSS: missing links {sorted(expected)}")


def check_output():
    private_names = {
        ".git", ".github", ".env", "__pycache__", "backup", "config.json",
        "publication.json", "blogBase.json", "render.json", "requirements.txt",
    }
    source_extensions = {".py", ".pyc", ".pyi", ".pyw", ".sh", ".ps1", ".yml", ".yaml", ".md"}
    require((DOCS / "gitiu-demos.css").is_file() == (DOCS / "gitiu-demos.js").is_file(),
            "Incomplete demo assets")
    for file in DOCS.rglob("*"):
        require(not file.is_symlink(), f"Unexpected symlink {file}")
        require(file.name not in private_names and file.suffix.lower() not in source_extensions,
                f"Source file in published site: {file}")


def main():
    config = read_json(ROOT / "config.json")
    home = config["homeUrl"]
    origin = urlsplit(home)
    require(
        origin.scheme == "https"
        and origin.hostname
        and origin.username is None
        and origin.password is None
        and origin.path in ("", "/")
        and not re.search(r"[\s\\?#]", home),
        "homeUrl must be an HTTPS site root",
    )
    site = home.rstrip("/") + "/"
    repo = config.get("repository")
    require(
        isinstance(repo, str)
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+", repo)
        and repo.rsplit("/", 1)[1] not in (".", ".."),
        "repository must be a GitHub owner/repo name",
    )
    mapping = read_json(ROOT / "publication.json")
    base = read_json(ROOT / "blogBase.json")
    posts = base["postListJson"]
    pages = base["singeListJson"]
    entries = posts | pages
    require(posts and posts.keys().isdisjoint(pages), "Empty post list or duplicate Issue")
    require({p["postUrl"] for p in pages.values()} == {s + ".html" for s in config["singlePage"]},
            "Incomplete standalone pages")
    require(len(list((ROOT / "backup").glob("*.md"))) == len(entries), "Incomplete Markdown backups")
    check_output()

    paths = {p["postUrl"] for p in posts.values()}
    actual = {p.relative_to(DOCS).as_posix() for p in (DOCS / "post").glob("*.html")}
    reserved = {item["path"] for item in mapping.values()}
    redirects = {
        f"post/{number}.html": item["path"]
        for number, item in mapping.items()
        if item["path"] in paths and f"post/{number}.html" not in reserved | paths
    }
    require(actual == paths | set(redirects) and len(paths) == len(posts), "Missing, stale or duplicate post routes")
    for source, dest in redirects.items():
        content = (DOCS / source).read_text(encoding="utf-8")
        require(f'content="0;url=/{dest}"' in content and f'href="/{dest}"' in content,
                f"{source}: expected a redirect to {dest}")
    for filename in ("gitiu-post-meta.json", "postList.json"):
        index = read_json(DOCS / filename)
        require(index.keys() - {"labelColorDict"} == posts.keys(), f"{filename}: wrong Issue set")
        for key, post in posts.items():
            require(all(index[key][k] == post[k] for k in ("postUrl", "postTitle", "createdDate")),
                    f"{filename}: wrong metadata for {key}")

    Page("index.html", site, "")
    page_count = 1 + (len(posts) - 1) // config["onePageListNum"]
    pagination = {f"page{n}.html" for n in range(2, page_count + 1)}
    require(pagination == {p.name for p in DOCS.glob("page[0-9]*.html")}, "Incorrect pagination")
    for name in sorted(pagination):
        Page(name, site)
    Page("talk.html", site)
    if (DOCS / "pages/talk.html").exists():
        Page("pages/talk.html", site, "talk.html")
    archive = Page("tag.html", site)
    expected_archive = sorted((p["postUrl"], p["createdDate"]) for p in posts.values())
    require(sorted(archive.entries) == expected_archive, "Incorrect dates or entries in static archive")

    for key, entry in entries.items():
        number = key.removeprefix("P")
        path = entry["postUrl"]
        if number in mapping:
            original = mapping[number]
            require((path, entry["createdAt"]) == (original["path"], original["published"]),
                    f"Issue #{number}: original permalink or timestamp changed")
        date = datetime.fromtimestamp(entry["createdAt"], LOCAL).date().isoformat()
        require(entry["createdDate"] == date, f"{path}: expected local date {date}")
        Page(path, site).check_entry(number, entry, repo)
    check_feed(entries, site)
    print(f"Verified {len(posts)} posts, {len(pages)} standalone pages, archive, comments and RSS")


if __name__ == "__main__":
    main()
