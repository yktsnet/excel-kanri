[🇬🇧 English](README.md) | [🇯🇵 日本語](README.ja.md)

# excel-kanri

[![CI](https://github.com/yktsnet/excel-kanri/actions/workflows/ci.yml/badge.svg)](https://github.com/yktsnet/excel-kanri/actions/workflows/ci.yml)

A toolkit you clone and use. It adds web-form document generation, automatic PDF conversion of a shared folder, and full-text search to an existing Excel-based workflow without breaking it (generic modules + a FastAPI/React reference implementation).

![app demo: login → document generation → PDF preview → search](docs/app-demo.gif)

## Quick start

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)

### Setup

```bash
docker compose up -d --build
```

- App: http://localhost:8000

The app starts with `DEMO_MODE=true`, so the login screen shows `viewer` / `editor` tabs with demo credentials pre-filled. Log in as `editor` to try the whole flow: generate a document, browse and preview it, then search. Demo startup also seeds Route B (shared folder) samples, so you can see entries with the `shared` badge too.

## Overview

Staff keep working in Excel, and documents from either of two input routes can be browsed as PDFs. Full-text search covers documents generated in the web UI.

- **Route A (Web UI generation)**: form input → recorded in SQLite → values filled into a template Excel → converted to PDF. The list is a table with columns for each document type (such as name and room number), and a PDF opens only when you select its row
- **Route B (shared-folder watching)**: place or save an Excel file in `shared/` → change detected → PDF auto-updated (overwritten in place). These files have no DB record, so they appear only in the file list (PDF list), where a badge distinguishes them from Route A's table

The first application is move-in/move-out paperwork for a property management company, but all domain-specific artifacts (templates, mappings, seed data) live only in `examples/mansion/`. Replace those, and you can use the toolkit in another industry.

## Architecture

PDF generation has two entry points: creating a document from the web UI, and picking up a file dropped into the shared folder. Both converge on Gotenberg and produce the same output.

```mermaid
flowchart TD
    UI["🖥️ React UI"] -->|"POST /api/generate"| API["🌐 FastAPI"]
    SHARED[/"📂 drop into shared/"/] -->|"watchdog"| WATCH["👀 watch_convert"]
    API --> XLSX["📊 .xlsx"]
    API --> DB[("🗄️ SQLite + FTS5")]
    XLSX --> GB{{"🔄 Gotenberg"}}
    WATCH --> GB
    GB --> PDF["📄 .pdf"]
    PDF -.->|"browse (search: web UI documents only)"| UI
```

Output goes to `generated/` (via the web UI) or `shared/` (via the watcher), and is served through `GET /api/files` / `/api/pdf`. `/api/search` covers documents generated via the web UI only. openpyxl writes the `.xlsx` files.

The code has three layers, with one-way dependencies from the bottom up.

- `packages/`: generic modules with no dependency on the app (`template_fill` = mapping YAML + data → xlsx filling, `watch_convert` = directory watching + debounce). Contains no domain vocabulary
- `app/`: FastAPI + React. The web application assembled from the packages (also generic)
- `examples/mansion/`: the example application. Template Excel files, mapping YAML, seed data (fictional forms only)

## Tech stack

| Layer | Technology | Reason |
|---|---|---|
| Backend API | Python / FastAPI | Runs in the same Python runtime as `watchdog` and `openpyxl`, so a self-hosted setup needs nothing more than `pip install` |
| Frontend | React + Vite + TypeScript | FastAPI serves the build output statically, so production needs no separate web server such as Nginx |
| Styling / UI | Tailwind CSS, shadcn/ui | shadcn/ui copies components into the repo, where you can customize them freely, and has the ones business apps need (Table, Form, Dialog) |
| Database | SQLite + FTS5 | One file-based embedded DB covers both record-keeping and full-text search, avoiding a separate search backend |
| PDF conversion | Gotenberg (Docker container) | Delegates to a dedicated conversion container over HTTP instead of installing LibreOffice on the app server, so there is no `subprocess` to manage and the app code stays simple |
| Auth | JWT (passlib + python-jose) | Roles are limited to two values, `viewer` / `editor`, with no admin role and no separate session store |

## Design decisions

Only what you need to decide whether to adopt it. [docs/design-decisions.md](docs/design-decisions.md) has each decision in full (what was rejected, and at what point to reconsider).

- **Three layers with domain separation**: property-management vocabulary appears only in templates, mappings, and form definitions, and the machinery (filling, watching, converting, searching, viewing) turned out to need none of it. The structure (`packages/` → `app/` → `examples/`) has marked this boundary from the start, with reuse or extraction for other industries in mind
- **Distributed as a clone-and-use reference**: nothing is published to PyPI. Publishing to a registry brings ongoing costs (versioning, backward compatibility, English docs), so we pay the cost of generalizing only after real users appear
- **Demos ship with the repo**: people get the project by cloning it, so the demo audience is developers (and future me). Each module has a VHS `.tape` and GIF, and one `docker compose up` runs the whole app, so the repo alone is enough to evaluate it
- **Search stops at FTS5**: keyword search solves the problem (the effort of finding past documents). Natural-language search (Gemini Text-to-SQL) is a nice extra, not a differentiator, so it is deferred until after the MVP
- **Development targets WSL2, production targets a VPS / on-prem Linux**: edits saved directly to the WSL2 filesystem from Windows Explorer or Excel trigger `inotify` events correctly, so you can test Route B's file watching without an extra file-sharing server. Production assumes a separately set up shared directory such as Samba

## Usage

[docs/usage.md](docs/usage.md) covers the Web App's API, environment variables, and standalone use of the `packages/` CLIs. In brief:

- **Route A**: generate documents with `POST /api/generate` (editor only), show a table per document type with `GET /api/documents`, and view PDFs on demand or search them with `GET /api/pdf/{path}` / `GET /api/search`
- **Route B**: a file placed or saved in `shared/` automatically shows up as a PDF. It appears only in the `GET /api/files` PDF list (no web UI steps needed)
- **CLI**: `python -m packages.template_fill` / `python -m packages.watch_convert` work standalone, without `app/`

Standalone demo of `watch_convert` (directory watching → command execution once a file settles):

![watch_convert demo](packages/watch_convert/demo.gif)

## Scope

### Focus

- Retrofitting an existing Excel workflow (web input, automatic PDF conversion, full-text search)
- Simple auth with only two roles, `viewer` / `editor` (no admin role)
- `packages/` are generic, `app`-independent modules reusable in other projects

### Out of scope (post-MVP)

- Natural-language search (Text-to-SQL via the Gemini API)
- Deployment guide and Samba setup
- Publishing `packages/` to PyPI

## Development

Local development without Docker:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
npm install
```

```bash
uvicorn app.main:app --reload   # backend :8000
npm run dev                     # frontend :5173
```

Verification:

```bash
python -m pytest       # tests for packages/ and app/
npm run typecheck       # TypeScript type check
npm run build           # frontend build (includes type check)
```

Nix users can also use `shell.nix` (`nix-shell`) as an optional shortcut. The steps above are the official ones.
