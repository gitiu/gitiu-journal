"""Test a starter ZIP just exported from trusted Gitiu Journal sources."""

import argparse
import json
import os
import sys
from html import escape
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from export_starter import ENGINE_FILES, SITE_FILES

REPO = "journal-example/journal-example.github.io"
ORIGIN = "https://journal-example.github.io"
CREATED_AT = "2025-01-02T08:30:00Z"


def issue(number, title, label, *, owner="journal-example", comments=0):
    return {
        "number": number,
        "title": title,
        "body": f"{title}的正文。",
        "labels": [{"name": label}],
        "created_at": CREATED_AT,
        "updated_at": CREATED_AT,
        "state": "open",
        "user": {"login": owner},
        "comments": comments,
    }


class IssueFixture:
    repo = REPO

    def __init__(self):
        self.records = [
            issue(1, "关于此站", "about"),
            issue(2, "友情链接", "link"),
            issue(3, "第一封信", "文章", comments=1),
            issue(4, "访客误投的内容", "文章", owner="visitor"),
        ]

    def issues(self):
        return iter(self.records)

    def labels(self):
        return [
            {"name": name, "color": "456789"}
            for name in ("about", "link", "文章", "说说")
        ]

    def pinned(self, number):
        return number == 3

    def comments(self, number):
        if number != 3:
            return []
        return [
            {"body": "留言样例", "created_at": CREATED_AT, "user": {"login": "reader"}}
        ]

    def markdown(self, text):
        return f"<p>{escape(text)}</p>"


def check_starter(archive: Path) -> None:
    expected = {
        *SITE_FILES,
        *(f"engine/{name}" for name in ENGINE_FILES),
        "engine/README.md",
        "README.md",
        "MAINTENANCE.md",
        "config.json",
        "publication.json",
    }
    with TemporaryDirectory(prefix="gitiu-starter-check-") as scratch:
        workspace = Path(scratch)
        site = workspace / "new-blog"
        with ZipFile(archive) as zip_file:
            paths = zip_file.namelist()
            if set(paths) != expected or len(paths) != len(expected):
                raise ValueError("Unexpected paths or duplicates in the starter")
            zip_file.extractall(site)

        config_path = site / "config.json"
        config = json.loads(config_path.read_bytes())
        if {"engineRepository", "BLOG_ENGINE_VERSION"} & config.keys():
            raise ValueError("The starter must use the bundled engine")
        config.update(repository=REPO, homeUrl=ORIGIN, title="新的博客")
        config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

        test_env = os.environ.copy()
        for key in ("BLOG_ENGINE_TOKEN", "GITHUB_TOKEN", "GH_TOKEN"):
            test_env.pop(key, None)
        run(
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
            cwd=site / "engine",
            env=test_env,
            check=True,
        )
        cli = [sys.executable, "-B", str(site / "tools/build_site.py")]
        run(
            [*cli, "preview", "--output", str(workspace / "preview")],
            env=test_env,
            check=True,
        )
        sys.path.insert(0, str(site / "engine"))
        from gitiu_engine.build import build

        repo = IssueFixture()

        def assemble(name):
            snapshot = workspace / f"{name}-snapshot"
            release = workspace / name
            build(repo, site, snapshot)
            run(
                [*cli, "assemble", str(snapshot), str(release)],
                env=test_env,
                check=True,
            )
            return release

        first = assemble("first")
        first_post = first / "docs/post/3.html"
        assert first_post.is_file()
        assert not (first / "docs/post/4.html").exists()
        markup = first_post.read_text(encoding="utf-8")
        assert "第一封信" in markup and "留言样例" in markup
        assert (
            f"{ORIGIN}/post/3.html" in markup
            and f"https://github.com/{REPO}/issues/3" in markup
        )
        assert "新的博客</span>" in markup
        assert {p.name for p in first.iterdir()} == {
            "README.md",
            "blogBase.json",
            "backup",
            "docs",
        }
        assert f"https://github.com/{REPO}/issues/new?" in (
            first / "README.md"
        ).read_text(encoding="utf-8")

        repo.records[2].update(title="第一封信，修订版", body="这是修订后的正文。")
        updated = assemble("updated")
        revision = (updated / "docs/post/3.html").read_text(encoding="utf-8")
        assert "第一封信，修订版" in revision and "这是修订后的正文。" in revision
        assert f"{ORIGIN}/post/3.html" in revision

        repo.records[2]["state"] = "closed"
        repo.records.append(issue(5, "下一篇文章", "文章"))
        closed = assemble("closed")
        assert not (closed / "docs/post/3.html").exists()
        assert (closed / "docs/post/5.html").is_file()
        assert "下一篇文章" in (closed / "docs/rss.xml").read_text(encoding="utf-8")
    print("Fresh starter passed preview, first publication, edit, comments and closure")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Newly exported starter ZIP")
    check_starter(parser.parse_args().archive)
