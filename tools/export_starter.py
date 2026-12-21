"""Export a clean, shareable Gitiu Journal starter ZIP from both source repos."""

import argparse
import ast
import json
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

PROJECT = Path(__file__).resolve().parents[1]
# Site data belongs to the individual blog. Ship reusable source files only.
SITE_FILES = (
    ".gitattributes",
    ".gitignore",
    ".github/workflows/blog-build.yml",
    ".github/workflows/journal-check.yml",
    "static/cat.svg",
    "static/journal-nav.js",
    "static/plugins/lightbox.js",
    "tools/build_site.py",
    "tools/gitiu-image-optimize.py",
    "tools/journal-audit.py",
    "tools/preview_snapshot.py",
    "tools/render.py",
    "tools/repository-links.md",
    "tools/requirements.in",
    "tools/requirements.txt",
    "tools/warm-pages.py",
    "tools/home/autograph.svg",
    "tools/home/days.js",
    "tools/home/home.css",
    "tools/home/home.js",
    "tools/home/lake.svg",
    "tools/home/motion.js",
    "tools/journal/archive.css",
    "tools/journal/archive.js",
    "tools/journal/base.css",
    "tools/journal/copy.js",
    "tools/journal/friends.css",
    "tools/journal/friends.js",
    "tools/journal/heading.css",
    "tools/journal/journal.css",
    "tools/journal/pages.py",
    "tools/journal/photos.js",
    "tools/journal/postmark.svg",
    "tools/journal/reading.css",
    "tools/journal/reading.js",
    "tools/journal/ridge.svg",
    "tools/journal/stamps.svg.txt",
    "tools/journal/talk.css",
    "tools/journal/templates/home.html",
    "tools/journal/templates/page.html",
    "tools/journal/theme.html",
    "tools/journal/toc.js",
    "tools/journal/viewer.css",
    "tools/journal/worker.js",
    "static/logos/gitiu-cat.svg",
    "static/logos/gitiu-cat-dark.svg",
    "static/logos/gitiu-fold.svg",
    "static/logos/gitiu-fold-dark.svg",
    "static/logos/gitiu-neighbor.svg",
    "static/logos/gitiu-seal.svg",
    "static/logos/gitiu-seal-dark.svg",
    "static/logos/mark.svg",
)
ENGINE_FILES = (
    ".gitignore",
    "pyproject.toml",
    "blog_engine.py",
    "gitiu_engine/__init__.py",
    "gitiu_engine/__main__.py",
    "gitiu_engine/build.py",
    "gitiu_engine/cli.py",
    "gitiu_engine/github.py",
    "gitiu_engine/model.py",
    "tests/test_build.py",
    "tests/test_github.py",
    "tests/test_model.py",
)
STARTER_CONFIG = {
    "repository": "your-name/your-blog",
    "title": "我的博客",
    "subTitle": "写下想记住的日常",
    "homeUrl": "https://journal.example",
    "avatarUrl": "/logos/mark.svg",
    "brandLogo": "",
    "email": "41898282+github-actions[bot]@users.noreply.github.com",
    "startSite": "",
    "singlePage": ["link", "about"],
    "onePageListNum": 10,
    "urlMode": "issue",
    "yearColorList": ["#bc4c00", "#0969da", "#1f883d", "#A333D0"],
}


def read_source(root: Path, name: str) -> bytes:
    path = root / name
    if (
        path.is_symlink()
        or not path.is_file()
        or not path.resolve().is_relative_to(root)
    ):
        raise ValueError(f"Expected a regular source file: {path}")
    return path.read_bytes().replace(b"\r\n", b"\n")


def engine_version(engine: Path) -> str:
    metadata = tomllib.loads(read_source(engine, "pyproject.toml").decode())
    if metadata["project"]["name"] != "gitiu-journal-engine":
        raise ValueError("Expected the Gitiu Journal engine source")
    version_code = ast.parse(read_source(engine, "gitiu_engine/__init__.py"))
    for node in version_code.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(name, ast.Name) and name.id == "__version__"
            for name in node.targets
        ):
            version = ast.literal_eval(node.value)
            if isinstance(version, str) and version:
                return version
    raise ValueError("The engine version is missing")


def package_sources(engine: Path) -> tuple[str, dict[str, bytes]]:
    version = engine_version(engine)
    files = {name: read_source(PROJECT, name) for name in SITE_FILES}
    files.update({f"engine/{name}": read_source(engine, name) for name in ENGINE_FILES})
    files["engine/README.md"] = (
        b"# Gitiu Journal Engine\n\nThe content engine for Gitiu Journal.\n"
    )
    files["config.json"] = (
        json.dumps(STARTER_CONFIG, ensure_ascii=False, indent=4) + "\n"
    ).encode()
    files["publication.json"] = b"{}\n"
    files["MAINTENANCE.md"] = read_source(PROJECT, "tools/starter/MAINTENANCE.md")
    files["README.md"] = (
        f"# Gitiu Journal {version}\n\n"
        "使用 GitHub Issue 写文章，自动生成和发布静态博客。\n\n"
        "从空仓库搭建，请打开[安装与维护手册](MAINTENANCE.md)。"
        "这里已经包含页面模板、自动发布流程和引擎。\n"
    ).encode()
    return version, files


def export_starter(engine: Path, output: Path) -> None:
    if output.suffix.lower() != ".zip":
        raise ValueError("The output filename must end with .zip")
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Choose a new output file: {output}")
    version, files = package_sources(engine.resolve())
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".journal-export-", dir=output.parent) as temp:
        draft = Path(temp) / "starter.zip"
        with ZipFile(draft, mode="x", compression=ZIP_DEFLATED) as archive:
            for name, content in sorted(files.items()):
                item = ZipInfo(name)
                item.compress_type = ZIP_DEFLATED
                item.create_system = 3
                item.external_attr = 0o100644 << 16
                archive.writestr(item, content)
        if output.exists() or output.is_symlink():
            raise FileExistsError(f"Output appeared during export: {output}")
        draft.rename(output)
    print(f"Gitiu Journal {version}: {len(files)} files in {output.resolve()}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--engine", type=Path, required=True, help="Path to the engine source"
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="New starter ZIP file"
    )
    args = parser.parse_args()
    try:
        export_starter(args.engine, args.output)
    except (KeyError, OSError, ValueError) as error:
        parser.exit(1, f"Export failed: {error}\n")


if __name__ == "__main__":
    main()
