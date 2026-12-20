# AGENTS.md

## Scope and safety
- Applies repository-wide to `doc-viewer`, a Python launcher and Zensical theme override bundle that previews one or more Markdown directories with mixed LTR/RTL content.
- Never read, create, or commit `.env`/`.env.*` files or other secrets; `.env` and `.env.*` are gitignored.
- Do not add generated preview or build artifacts to the repository.

## Stack and runtime
- Prerequisites: Python 3.9+ and Docker for default mode; Python 3.11+ for a `--local` virtual environment.
- Local Python dependencies use only `pip` and `requirements.txt`; there is no lockfile, CI config, build step, test suite, linter, or typechecker.

## Commands
- Default Docker preview: `./serve-docs /path/to/docs`
- Local setup and preview: `python3 -m venv .venv && . .venv/bin/activate && python -m pip install -r requirements.txt`, then `./serve-docs --local --lang en /path/to/docs`
- `./serve-docs --help` lists options; defaults are `DOCS_LANG=fa`, `DOCS_PORT=8000`, `--direction auto`, and host `127.0.0.1`.

## Invariants and gotchas
- Keep the Zensical version aligned between `requirements.txt` and `IMAGE` in `serve-docs.py`.
- Docker mode mounts this repo read-only at `/viewer` and each source read-only under `/collections/<index>/<name>`, then runs the image's `python3 /viewer/serve-docs.py --local ...`; host `--local` uses the active Python environment.
- Local mode mirrors sources into a temp directory prefixed `doc-viewer-` and polls about every 1s; Zensical watches that mirror, not the original source directories. Hidden files/directories and symlinks resolving outside their source collection are skipped; a `TMPDIR` resolving inside a source aborts.
- `zensical.toml.in` is rendered with `str.format` in `serve_local`; double literal braces and update the format arguments if adding placeholders.
- Keep `serve-docs` able to resolve its own path and run via both direct execution and `bash /path/to/doc-viewer/serve-docs ...`; it execs `python3 serve-docs.py`.
- Preserve legacy `./serve-docs DIRECTORY PORT` parsing: when `--port` is omitted and exactly two positional directories are given, a numeric non-directory second argument is treated as the port before the `DOCS_PORT` fallback.
- Reading direction: initial mode comes from page front-matter `direction` when valid (`ltr`/`rtl`/`auto`), otherwise site `--direction`; a stored toolbar choice wins. Auto sets per-block `dir="auto"`; CSS keeps code and Mermaid LTR. Front-matter `lang` sets the content `lang` attribute; `fa` switches toolbar labels and generated home title to Persian.
- `overrides/main.html` loads bundled `overrides/assets/js/mermaid.min.js` only when page content contains `class="mermaid"`; keep that class in the Mermaid superfence config.
- Bundled assets under `overrides/assets/fonts/` and `overrides/assets/js/mermaid.min.js` include license files; keep those licenses with the assets.
- Update `README.md` when CLI flags, defaults, setup, or mixed-direction behavior changes.

## Verification
- Launcher/CLI changes: run `./serve-docs --help`, invalid port/language/missing-directory checks, single vs multiple directories, and legacy `DIRECTORY PORT` form.
- Preview changes: run in the intended mode (Docker or `--local` with `.venv`), confirm the preview URL, live reload of an edited Markdown file, and clean exit on Ctrl+C/SIGTERM (interrupt exits 130).
- UI/i18n changes: check English and Persian (`--lang fa`) labels, Auto/LTR/RTL controls, mixed LTR/RTL paragraphs, front-matter `lang`/`direction`, code blocks staying LTR, and offline Mermaid rendering.
- Before finishing: confirm version pins stay aligned and no generated preview artifacts were added to the repository.

## Docs
- `README.md` — user-facing CLI usage, multi-directory URL/landing behavior, mixed-direction authoring, and Zensical docs links.
