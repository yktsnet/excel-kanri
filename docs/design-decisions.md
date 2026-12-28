[🇬🇧 English](design-decisions.md) | [🇯🇵 日本語](design-decisions.ja.md)

# Design decisions

excel-kanri's design decisions in full. Each entry records what was chosen and why. For the essentials only, see [Design decisions in the README](../README.md#design-decisions).

## Production and development environments

* **Production environment**: a VPS or on-premises Linux server
* **Local development environment**: Windows + WSL2 (the Windows machine accesses the WSL2 filesystem directly)

When you edit and save files on the WSL2 filesystem (`\\wsl.localhost\...`) directly from Windows Explorer or Excel, the Linux kernel in WSL receives the `inotify` events correctly. You can therefore test file watching triggered by Windows-side operations without setting up an extra file-sharing server (such as Samba). In production, a shared directory such as Samba or WebDAV is set up on the on-premises Linux server or VPS, and employees edit and save the resident-list master Excel file from their PCs directly in that shared folder.

## File-processing and Web UI design

* **Document generation flow (Route A)**:
  1. An employee submits the document type and required fields from the web app's input form.
  2. FastAPI records it in SQLite, and `openpyxl` fills the values into a template Excel to produce a `.xlsx`.
  3. An HTTP request to the Gotenberg container converts it to `.pdf`, which is saved in `generated/`.
* **Shared-folder watching flow (Route B)**:
  1. An employee places or saves an Excel file into `shared/`.
  2. The server side (Python `watchdog`) detects the file being created, modified, or moved, and waits until the events settle (debounce).
  3. An HTTP request to the Gotenberg container automatically updates the `.pdf` (overwritten in place).
* **Role of the Web UI**: it has three jobs: input (Route A), viewing (Route A + B), and search (Route A only). **No Excel download button is provided** (on the web you can only view and print the read-only PDF).

Rendering Excel pixel-perfectly in a browser requires heavyweight middleware such as LibreOffice Online, whereas the browser's native PDF rendering shows a PDF instantly and accurately. In Route A, SQLite is the single source of truth for the data, and with no download button, people cannot download the generated Excel file from the web and edit it by hand. Route B's Excel files can be edited directly from Windows, so they don't need a web download either.

## Web application tech stack

The priority was easy self-hosting with everything in Python: FastAPI runs in the same runtime as `watchdog` and `openpyxl`, so `pip install` is enough for setup. FastAPI serves React's build assets statically, so production needs no separate web server such as Nginx and no reverse proxy for Gotenberg. PDF conversion goes over HTTP to a dedicated Gotenberg container instead of a LibreOffice installed directly on the app server, so there is no `subprocess` to manage and the app code stays simple. shadcn/ui copies components into the repo, where you can customize them freely, and it has the components business apps need (Table, Form, Dialog).

See the [README's Tech Stack](../README.md#tech-stack) table for the reasoning behind each layer.

## Natural-language interface

* **LLM**: Gemini API
* **Approach**: reuse the "Text-to-SQL" mechanism that already works in another project. To keep it generic as OSS, the API key is read straight from an environment variable.

This has been deferred from the MVP (see "Search in the MVP" below for why).

## Authentication and authorization design

* **Auth method**: JWT (access token)
* **Roles**:
  * `viewer`: file listing, PDF preview/print, and search only
  * `editor`: everything `viewer` can do, plus document creation via Route A (`POST /api/generate`)
* **User management**: users are stored in a SQLite `users` table (added to the existing DB). No admin role is provided; users are added via seed data or environment variables.
* **Demo mode** (`DEMO_MODE=true`): the login page shows `viewer` / `editor` tabs with demo credentials pre-filled, and sample data (documents and users) is pre-seeded at startup.
* **Normal mode** (`DEMO_MODE=false`): only a plain email + password login screen is shown. Roles are tied to the account.

Seed data at deploy time covers all user management, so there is no admin UI, which keeps things simple. A single `DEMO_MODE=true` variable brings up a demo environment right away, which makes the project easier to evaluate and adopt when published as OSS.

## What this repo is: the toolkit and the example application

This repo is "a toolkit that retrofits web input, PDF viewing, and search onto an existing Excel workflow"; property management is only its first application. Three layers: `packages/` (generic modules, no domain vocabulary) → `app/` (assembled from FastAPI + React) → `examples/mansion/` (templates, mappings, seed data). Domain-specific artifacts live only in `examples/`; a client's actual templates and real data are never included in the repo (fictional forms only).

Property-management vocabulary appears only in template Excel files, YAML mappings, and form definitions, and the machinery (filling, watching, converting, searching, viewing) turned out to be entirely domain-free. This machinery is what future client projects and OSS users in other industries want, so the structure has marked the boundary from the start. `packages/` has a one-way dependency (it never imports `app`), and external dependencies (Gotenberg, paths, time) are injected as arguments. So even extracting it into a registry package later would take little more than moving directories.

## Distribution model: clone and use (no registry publication)

The whole repo is published as "a reference implementation you clone and use." No PyPI package is published. Users clone it and swap `examples/` for their own forms and mappings.

Publishing to a registry brings ongoing costs: versioning, backward compatibility, and English documentation. We pay the cost of generalizing only after real users appear. The runtime decides the language and registry; we don't decide up front to "standardize on npm / pip." This repo is built on the Python ecosystem (openpyxl / watchdog / FastAPI), so it's written in Python, and it isn't code that users bundle into their own builds, so it needs no registry.

## Demos: no hosted URL, VHS and a one-command launch

There is no permanent hosted demo URL. Each module's demo is a GIF generated from a VHS `.tape` in the repo. For the whole app, the MVP is complete when a single `docker compose up` starts it with `DEMO_MODE=true`.

People get the project by cloning it, so the demo audience is developers (and future me), not end users. VHS and the README are the right way to reach them, and committing the `.tape` makes the demo itself reproducible and maintainable. A hosted URL would need a Gotenberg container running permanently on a VPS and abuse protection for the generation API, and visitors couldn't try Route B (folder watching) anyway. A one-command local startup is enough to let people evaluate the project, and if a hosted URL is ever needed (for an interview or a portfolio), we can put it on a VPS with `DEMO_MODE` as is.

## Search in the MVP: up to FTS5, Gemini comes later

The MVP includes keyword search (SQLite FTS5) and a search UI. Natural-language search (Gemini Text-to-SQL) is post-MVP.

Keyword search solves the problem, which is the effort of digging up past contracts. The generation feature already records data in SQLite, so adding an FTS5 table and a search bar costs little. LLM integration is an extra, not a differentiator, and requiring an API key makes demos and evaluation harder. It can be added on top of FTS5 later, so deferring it costs nothing extra.

## Official setup steps: venv / npm (Nix is optional)

The canonical setup steps in the README and docs are `python -m venv` + `pip install -r requirements.txt` + `npm install`. `shell.nix` is maintained as an optional shortcut for Nix users.

Most intended users (developers who clone the repo) don't use Nix, and instructions that start from Nix would be a barrier to entry. `shell.nix` only sets up the dev machine's toolchain (python313 / node22); neither the daily dev loop nor the documentation assumes it.
