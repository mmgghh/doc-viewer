"""Preview one or more Markdown directories with Zensical."""

import argparse
import csv
from importlib import resources
import io
import json
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile


VIEWER = Path(__file__).resolve().parent
IMAGE = "zensical/zensical:0.1.7"


def port_number(value):
    if not re.fullmatch(r"[0-9]{1,5}", value) or not 1 <= int(value) <= 65535:
        raise argparse.ArgumentTypeError("port must be an integer from 1 to 65535")
    return int(value)


def parse_args():
    parser = argparse.ArgumentParser(
        prog="serve-docs",
        description="Preview Markdown directories with Zensical.",
        epilog="The legacy form ./serve-docs DIRECTORY PORT is also supported.",
    )
    parser.add_argument("paths", nargs="+", metavar="DIRECTORY")
    parser.add_argument("-p", "--port", type=port_number, help="preview port (DOCS_PORT or 8000)")
    parser.add_argument("-l", "--lang", default=os.environ.get("DOCS_LANG", "fa"),
                        help="theme language, e.g. en, fa, ar (DOCS_LANG or fa)")
    parser.add_argument("-d", "--direction", choices=("auto", "ltr", "rtl"), default="auto",
                        help="initial reading direction (default: auto per paragraph)")
    parser.add_argument("--host", choices=("127.0.0.1", "0.0.0.0"), default="127.0.0.1",
                        help="listen on all interfaces with 0.0.0.0")
    parser.add_argument("--local", action="store_true", help="use the active Python environment instead of Docker")
    args = parser.parse_intermixed_args()

    if args.port is None and len(args.paths) == 2:
        last = args.paths[-1]
        if re.fullmatch(r"[0-9]+", last) and not Path(last).is_dir():
            try:
                args.port = port_number(args.paths.pop())
            except argparse.ArgumentTypeError as error:
                parser.error(str(error))
    if args.port is None:
        try:
            args.port = port_number(os.environ.get("DOCS_PORT") or "8000")
        except argparse.ArgumentTypeError as error:
            parser.error(f"DOCS_PORT {error}")

    if not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", args.lang):
        parser.error("--lang must be a language code, such as en, fa or zh-TW")
    args.paths = [Path(path).expanduser().resolve() for path in args.paths]
    for path in args.paths:
        if not path.is_dir():
            parser.error(f"not a directory: {path}")
    if len(set(args.paths)) != len(args.paths):
        parser.error("each documentation directory must be supplied once")
    return args


def bind_mount(source, target):
    output = io.StringIO()
    csv.writer(output).writerow(["type=bind", f"source={source}", f"target={target}", "readonly"])
    return output.getvalue().removesuffix("\r\n")


def serve_docker(args):
    command = [
        "docker", "run", "--rm", "--init",
        "--publish", f"{args.host}:{args.port}:8000",
        "--mount", bind_mount(VIEWER, "/viewer"),
    ]
    paths = []
    for index, source in enumerate(args.paths, start=1):
        # Keep names for the collection URLs. The numeric parent disambiguates mounts.
        target = f"/collections/{index}/{source.name or 'docs'}"
        command.extend(["--mount", bind_mount(source, target)])
        paths.append(target)
    command.extend([
        "--entrypoint", "python3", IMAGE, "/viewer/serve-docs.py",
        "--local", "--host", "0.0.0.0", "--port", "8000",
        "--lang", args.lang, "--direction", args.direction, "--", *paths,
    ])
    os.execvp(command[0], command)


def collection_paths(docs, sources):
    if len(sources) == 1:
        return [(sources[0], docs)]
    collections = []
    reserved = {docs / "index.md"}
    for source in sources:
        name = re.sub(r"[^\w.-]+", "-", source.name).strip(".-") or "docs"
        target = docs / name
        number = 2
        while target in reserved:
            target = docs / f"{name}-{number}"
            number += 1
        reserved.add(target)
        collections.append((source, target))
    return collections


def source_files(collections):
    for source, target in collections:
        for directory, subdirs, files in os.walk(source):
            folder = Path(directory)
            subdirs[:] = [name for name in subdirs if not name.startswith(".")]
            for name in (*subdirs, *files):
                if name.startswith("."):
                    continue
                entry = folder / name
                destination = target / entry.relative_to(source)
                try:
                    info = entry.lstat()
                    if stat.S_ISLNK(info.st_mode):
                        # Recreate links to entries in this collection inside the preview.
                        link = entry.resolve(strict=True)
                        if link.is_relative_to(source):
                            yield destination, ("link", target / link.relative_to(source))
                    elif stat.S_ISREG(info.st_mode):
                        yield destination, ("file", entry, info.st_mtime_ns, info.st_ctime_ns, info.st_size)
                except (FileNotFoundError, RuntimeError):
                    # The next scan will see files being renamed or links being replaced.
                    continue


def sync_docs(collections, docs, scratch, previous, home):
    """Mirror changed files so Zensical can watch the actual preview tree."""
    entries = dict(source_files(collections))
    index = docs / "index.md"
    if index not in entries and docs / "README.md" not in entries:
        entries[index] = ("home", home)

    for destination in previous.keys() - entries.keys():
        destination.unlink(missing_ok=True)
        parent = destination.parent
        while parent != docs:
            try:
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent
    for destination, entry in entries.items():
        if previous.get(destination) == entry:
            continue
        kind, origin, *_ = entry
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            if kind == "file":
                shutil.copyfile(origin, scratch)
            elif kind == "link":
                scratch.symlink_to(origin)
            else:
                scratch.write_text(origin, encoding="utf-8")
        except FileNotFoundError:
            # A source file may disappear between the scan and copy.
            entries[destination] = previous.get(destination)
            continue
        scratch.replace(destination)
    return {path: entry for path, entry in entries.items() if entry is not None}


def theme_language(requested):
    try:
        templates = resources.files("zensical_ui").joinpath("templates", "partials", "languages")
    except ModuleNotFoundError:
        raise SystemExit("Install requirements.txt in the active environment or run without --local.") from None
    languages = {entry.name[:-5].lower(): entry.name[:-5]
                 for entry in templates.iterdir() if entry.name.endswith(".html")}
    code = requested.lower()
    language = languages.get(code) or languages.get(code.split("-")[0])
    if language is None:
        raise SystemExit(f"Zensical has no theme translation for {requested!r}. See README.md for supported codes.")
    return language


def serve_local(args):
    args.lang = theme_language(args.lang)
    persian = args.lang.split("-")[0] == "fa"
    title = "مستندات" if persian else "Documentation"
    intro = ("از فهرست کناری یک صفحه را انتخاب کنید." if persian
             else "Choose a page from the navigation.")
    home = f"# {title}\n\n{intro}\n"
    with tempfile.TemporaryDirectory(prefix="doc-viewer-") as directory:
        project = Path(directory).resolve()
        if any(project.is_relative_to(path) for path in args.paths):
            raise SystemExit("The temporary project is inside a source directory. Set TMPDIR outside the sources.")
        docs = project / "docs"
        docs.mkdir()
        collections = collection_paths(docs, args.paths)
        scratch = project / "staging"
        previous = sync_docs(collections, docs, scratch, {}, home)

        shutil.copytree(VIEWER / "overrides", project / "overrides")
        config = project / "zensical.toml"
        settings = (VIEWER / "zensical.toml.in").read_text(encoding="utf-8").format(
            site_name=json.dumps(title, ensure_ascii=False),
            language=json.dumps(args.lang),
            theme_direction=f'direction = "{args.direction}"' if args.direction != "auto" else "",
            reading_direction=json.dumps(args.direction),
        )
        config.write_text(settings, encoding="utf-8")
        command = [sys.executable, "-m", "zensical", "serve", "-f", str(config),
                   "-a", f"{args.host}:{args.port}"]
        if args.host == "127.0.0.1":
            print(f"Serving documentation at http://127.0.0.1:{args.port}/", flush=True)
        with subprocess.Popen(command, cwd=project) as process:
            try:
                while True:
                    try:
                        return process.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        previous = sync_docs(collections, docs, scratch, previous, home)
            finally:
                if process.poll() is None:
                    process.terminate()


def main():
    args = parse_args()
    if not args.local:
        if shutil.which("docker") is None:
            raise SystemExit("Docker was not found on PATH. See README.md for local setup.")
        print(f"Serving documentation at http://127.0.0.1:{args.port}/", flush=True)
        serve_docker(args)
    # Docker sends SIGTERM on stop. Run the same child cleanup as for Ctrl+C.
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    return serve_local(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
    except OSError as error:
        raise SystemExit(str(error)) from None
