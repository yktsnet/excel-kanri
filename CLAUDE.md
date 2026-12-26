@context/conventions.md
@context/structure.md

## What this repo is

"A toolkit that retrofits web input, PDF viewing and search onto an existing Excel workflow." Condominium management is the first application; domain-specific items (template Excel files, YAML mappings, seeds) live only in `examples/mansion/`. Do not bring domain vocabulary into `packages/` (general-purpose modules) or `app/` (assembly). Never put a client's real templates in the repo.

The whole repo is to be made public once the MVP is done. It is distributed as a "reference implementation you clone and use" (PyPI is not a goal). Demos are shown not with a permanent URL but with each module's VHS GIF (`.tape` included) plus a one-command `docker compose` startup.

## Commands

### Setup
```
nix-shell   # installs requirements.txt into the Python venv (.venv) automatically
npm install
```

Run every Python command with `nix-shell --run '<command>'`. The Bash tool starts a new shell on each call and does not keep the venv, so a bare `python3` fails with ModuleNotFoundError. Never run pip directly (add dependencies to requirements.txt and re-enter nix-shell to apply them).

### Development
```
uvicorn app.main:app --reload   # backend (:8000)
npm run dev                     # frontend (:5173)
```

### Verification
```
python -m py_compile {.py file}       # Python syntax check
python -m pytest                      # unit tests for packages/
npm run typecheck                     # TypeScript type check
npm run build                         # frontend build (includes type check)
```

## Architecture essentials

Three layers: `packages/` (general-purpose modules; no dependency on app; external dependencies injected as arguments) -> `app/` (FastAPI assembles the packages) -> `examples/mansion/` (templates, mappings and seeds of the example application).

The backend is Python FastAPI + SQLite FTS5. FastAPI serves the React/Vite (Tailwind CSS + shadcn/ui) build output statically (no Nginx needed).
PDF conversion is delegated to a Gotenberg container over HTTP (no LibreOffice subprocess management).

**Two input routes**:
- Route A: Web UI input -> FastAPI -> SQLite record -> generate from template with openpyxl -> PDF conversion with Gotenberg -> save to `generated/`
- Route B: an Excel file placed or saved in the `shared/` folder -> detected by watchdog -> PDF conversion with Gotenberg (same name, overwritten)

**Auth**: JWT (two roles: viewer / editor). `DEMO_MODE=true` enables the demo login screen and seed data.

## 検証手段

Always do these before a PR:
1. Syntax-check changed `.py` files with `python -m py_compile {file}`
2. If you changed `.ts` / `.tsx`: `npm run typecheck`
