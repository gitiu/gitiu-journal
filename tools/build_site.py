"""Build a checked journal release or serve a local style preview."""

import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import copy2, copytree, ignore_patterns
from string import Template
from subprocess import CalledProcessError, run
from sys import executable, stderr
from tempfile import TemporaryDirectory

PROJECT = Path(__file__).resolve().parents[1]
SNAPSHOT_DOCS = ("gitiu-post-meta.json", "postList.json", "rss.xml")
RELEASE_FILES = ("docs", "backup", "README.md", "blogBase.json")


def assemble(snapshot: Path, output: Path, *, local_images_only: bool = False) -> None:
    """Render a fresh snapshot and install only verified public output."""
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Choose a new output directory: {output}")
    if not snapshot.is_dir():
        raise FileNotFoundError(f"Snapshot directory not found: {snapshot}")

    output = output.resolve()
    if any(
        output.is_relative_to(source)
        for source in (snapshot.resolve(), PROJECT / "static", PROJECT / "tools")
    ):
        raise ValueError("Output must be outside the snapshot and source directories")

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".journal-build-", dir=output.parent) as work:
        stage = Path(work) / "stage"
        (stage / "docs").mkdir(parents=True)
        for name in SNAPSHOT_DOCS:
            copy2(snapshot / "docs" / name, stage / "docs" / name)
        for name in ("blogBase.json", "render.json"):
            copy2(snapshot / name, stage / name)
        readme = (snapshot / "README.md").read_text(encoding="utf-8").rstrip()
        links = (
            (PROJECT / "tools" / "repository-links.md")
            .read_text(encoding="utf-8")
            .strip()
        )
        config = json.loads((PROJECT / "config.json").read_bytes())
        links = Template(links).substitute(repository=config["repository"])
        (stage / "README.md").write_text(
            f"{readme}\n\n{links}\n", encoding="utf-8", newline="\n"
        )
        copytree(snapshot / "backup", stage / "backup")
        for name in ("config.json", "publication.json"):
            copy2(PROJECT / name, stage / name)
        for name in ("static", "tools"):
            copytree(
                PROJECT / name,
                stage / name,
                ignore=ignore_patterns("__pycache__", ".ruff_cache"),
            )

        image_args = ["--local-only"] if local_images_only else []
        run([executable, "-B", "tools/render.py"], cwd=stage, check=True)
        run(
            [executable, "-B", "tools/gitiu-image-optimize.py", *image_args],
            cwd=stage,
            check=True,
        )
        run([executable, "-B", "tools/journal-audit.py"], cwd=stage, check=True)

        release = Path(work) / "release"
        release.mkdir()
        for name in RELEASE_FILES:
            (stage / name).rename(release / name)
        if output.exists() or output.is_symlink():
            raise FileExistsError(f"Output appeared during the build: {output}")
        release.rename(output)


def preview(output: Path | None, port: int) -> None:
    from preview_snapshot import make_snapshot

    with TemporaryDirectory(prefix="gitiu-preview-") as work:
        snapshot = Path(work) / "snapshot"
        release = output or Path(work) / "site"
        make_snapshot(PROJECT, snapshot)
        assemble(snapshot, release, local_images_only=True)
        if output is not None:
            print(f"Preview generated at {release.resolve() / 'docs'}")
            return

        handler = partial(SimpleHTTPRequestHandler, directory=str(release / "docs"))
        with ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
            print(
                f"Open http://127.0.0.1:{server.server_port}/ (Ctrl+C to stop)",
                flush=True,
            )
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    release = commands.add_parser(
        "assemble", help="Build a release from the engine snapshot"
    )
    release.add_argument("snapshot", type=Path)
    release.add_argument("output", type=Path)
    release.add_argument(
        "--local-images-only",
        action="store_true",
        help="Optimize local images only, without downloading attachments",
    )

    sample = commands.add_parser(
        "preview", help="Preview styles with built-in example articles"
    )
    sample.add_argument("--output", type=Path, help="Write the preview and exit")
    sample.add_argument(
        "--port",
        type=int,
        default=4173,
        help="Port for the loopback preview server (default: 4173)",
    )

    args = parser.parse_args()
    try:
        if args.command == "assemble":
            assemble(
                args.snapshot, args.output, local_images_only=args.local_images_only
            )
            print(f"Built {args.output.resolve()}")
        else:
            preview(args.output, args.port)
    except (OSError, ValueError, CalledProcessError) as error:
        print(f"Build failed: {error}", file=stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
