# Doc Viewer

Preview Markdown folders with Zensical. The viewer supports English, Persian, other Zensical theme languages, and documents that mix left-to-right and right-to-left text.

## Run the preview

Use Python 3.9 or later and Docker. The launcher pulls the pinned Zensical image on first use and mounts the source folders read-only.

```sh
./serve-docs /path/to/docs
./serve-docs /path/to/docs 9000
./serve-docs --lang en --port 9000 /path/to/docs
./serve-docs --lang fa --direction rtl /path/to/docs
./serve-docs --lang ar /path/to/docs
./serve-docs --lang en "/path/to/English Docs" /path/to/persian-docs
```

You can also run `bash /path/to/doc-viewer/serve-docs /path/to/docs`.

Open the URL printed by the launcher. The defaults are Persian for the interface, automatic reading direction, and port 8000. Set `DOCS_LANG` or `DOCS_PORT` to change the defaults. The preview listens on the loopback interface. Use `--host 0.0.0.0` to make it reachable from other machines.

A single directory keeps its original page URLs. For multiple directories, each collection sits under its directory name as a URL prefix, with a suffix added when names collide. Relative Markdown links and images within each collection keep working. Existing `index.md` and `README.md` files can serve as landing pages. The viewer generates a home page when needed and mirrors source changes into a temporary preview directory.

With Make, use `make serve DOCS=/path/to/docs`, `make serve-en DOCS=/path/to/docs`, or `make serve-fa DOCS=/path/to/docs`. The Make targets also accept `DOCS_PORT=9000`.

### Run without Docker

Install the pinned dependencies in a Python 3.11 or later virtual environment, then launch with `--local`.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
./serve-docs --local --lang en /path/to/docs
```

## Mixed-language documents

Use **Auto**, **LTR**, or **RTL** above the article to change its reading direction. The browser remembers the selection. Auto lets the browser determine the direction of each paragraph, heading, list item, or table cell from its first strong character. The interface direction follows the selected theme language, unless you set `--direction ltr` or `--direction rtl`.

Set a page's own language and initial reading direction in its Markdown front matter.

```yaml
---
lang: fa
direction: rtl
---
```

Use a Markdown-enabled HTML block to give a section an explicit language and direction.

```html
<div lang="fa" dir="rtl" markdown="1">

English در ابتدای این جمله آمده است، اما جهت بخش راست‌به‌چپ است.

</div>
```

Use `<bdi dir="ltr">example.com</bdi>` to isolate an inline value where mixed-script punctuation needs explicit handling. Code blocks stay left-to-right. Fenced Mermaid diagrams render through Zensical's built-in integration using the bundled Mermaid script, so they work without internet access.

- [Zensical language codes and directionality](https://zensical.org/docs/setup/language/)
- [Zensical Mermaid diagrams](https://zensical.org/docs/authoring/diagrams/)
- [Zensical migration from MkDocs](https://zensical.org/docs/compatibility/mkdocs/migration/)
