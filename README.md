[🇬🇧 English](README.md) | [🇯🇵 日本語](README.ja.md)

# excel-kanri

[![CI](https://github.com/yktsnet/excel-kanri/actions/workflows/ci.yml/badge.svg)](https://github.com/yktsnet/excel-kanri/actions/workflows/ci.yml)

A toolkit that adds a web form, PDF conversion and search to the Excel templates you already use, without changing them. Clone it and swap in your own templates.

![Demo: log in, create a document, view the PDF, search](docs/app-demo.gif)

## Why

At a property management company, every new contract meant copying the last Excel file and retyping names and room numbers one by one. In spring, when many tenants move in and out, that work piled up. Finding an old document meant opening folders one at a time.

Moving to a dedicated document service would cut the retyping. But when the familiar templates and screens change, people have to relearn them, stop using the new tool, and tend to drift back to the old way. So the templates and the way people write in Excel stay as they are, and only the work behind them is automated.

| | Excel alone | With excel-kanri |
|---|---|---|
| Creating a document | Copy the last one and retype each field | Fill in a form; the values go into the current template and a PDF is made |
| People who prefer Excel | Save, then export a PDF | Save to the shared folder and the PDF is made |
| Finding an old document | Open folders one at a time | Documents made with the form are listed in a table and searchable. Those in the shared folder are picked from the PDF list |

## How it works

```mermaid
flowchart TD
    A(["👤 Uses the form"]) ==>|enter fields| API["FastAPI"]
    B(["👤 Writes in Excel"]) ==>|save| Shared[/"📂 Shared folder"/]
    API --> DB[("🗄️ SQLite<br/>records and search")]
    API -->|fill the template| Xlsx["📊 Excel"]
    Shared -->|detect the save| GB
    Xlsx --> GB{{"Gotenberg<br/>convert to PDF"}}
    GB --> PDF["📄 PDF"]
    PDF --> Web["🖥️ List, view and print on the web"]
    DB --> Web
```

There are two ways in. Both end as PDFs on the same screen.

- **Form (Route A)**: the fields are recorded in SQLite, written into the Excel template, and converted to PDF
- **Shared folder (Route B)**: a saved Excel file is detected, and a PDF with the same name is made next to it. Saving again updates the PDF

## Quick Start

With [Docker](https://www.docker.com/products/docker-desktop/), you can try everything on fictional templates and data.

```bash
docker compose up -d --build
```

Open http://localhost:8000 and log in from the `editor` tab, where the credentials are already filled in. To try the shared folder, save an Excel file to `shared/` in your clone.

[docs/usage.md](docs/usage.md) explains how to swap in your own templates and what to set before using it for real work.

## Tech Stack

| Part | Technology | Reason |
|---|---|---|
| API | Python / FastAPI | Writing Excel files (`openpyxl`) and watching a folder (`watchdog`) can be done in the same language |
| Screens | React + Vite + TypeScript, Tailwind CSS | FastAPI serves the built files, so no separate web server is needed |
| Records and search | SQLite + FTS5 | One file covers both the records and full-text search |
| PDF conversion | Gotenberg (Docker container) | Conversion is an HTTP request, with no LibreOffice on the app server |
| Authentication | JWT | No separate session store |

## Design Decisions

- **Keep the templates**: add a table that maps fields to cells, and the current Excel files work as they are
- **Keep two ways in**: people who do not want the form keep writing and saving in Excel
- **Show only PDFs on the web**: there is no Excel download, so records and documents stay in agreement
- **Stop at keyword search**: it is enough for finding past documents
- **Keep industry details in one place**: swap the templates and mappings to use it in another industry

[docs/design-decisions.md](docs/design-decisions.md) gives the reasons and lists what this setup cannot do.

## Scope

It is meant for workplaces that already run on Excel templates and do not want to change them. It does not include:

- Instructions for deploying to a server, or for setting up a shared folder such as Samba
- A screen for managing users
- Full-text search of documents saved to the shared folder

## Development

To run it without Docker, use the steps below. Nix users can run `nix-shell` instead of `python -m venv` and `pip install`.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
npm install

uvicorn app.main:app --reload   # API :8000
npm run dev                     # screens :5173
```

PDF conversion also needs Gotenberg (`docker run --rm -p 3000:3000 gotenberg/gotenberg:8`).

```bash
python -m pytest     # tests
npm run build        # type check and build
```

Behavior that must not break is approved by a person first, then written as a `Guarantee:` comment right before its test. [docs/guarantees.md](docs/guarantees.md) lists them all. Development follows [sdlc-kit](https://github.com/yktsnet/sdlc-kit).

## License

MIT
