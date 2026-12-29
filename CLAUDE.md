## What this repo is

"A toolkit that retrofits web input, PDF viewing and search onto an existing Excel workflow." Condominium management is the first application; domain-specific items (template Excel files, YAML mappings, seeds) live only in `examples/mansion/`. Do not bring domain vocabulary into `packages/` (general-purpose modules) or `app/` (assembly). Never put a client's real templates in the repo.

The whole repo is public. It is distributed as a "reference implementation you clone and use" (PyPI is not a goal). There is no permanent demo URL; demos are each module's VHS GIF (`.tape` included) and a one-command `docker compose` startup.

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
python -m pytest                      # tests for packages/ and app/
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

## Conventions

- Add type annotations in Python. No `any` in TypeScript
- Read external API keys and connection settings from `.env` (see `.env.example`)
- Put shadcn/ui components under `src/components/ui/` and custom components directly in `src/components/`
- Write Tailwind classes directly in JSX. Do not create separate style files

## 検証手段

Always do these before a PR:
1. Syntax-check changed `.py` files with `python -m py_compile {file}`
2. If you changed `.ts` / `.tsx`: `npm run typecheck`

## Guarantees

A guarantee is a promise made by the public functions and classes of `packages/` and the exceptions they raise (`fill_template`, `load_mapping`, `CellRef`, `is_target`, `PendingQueue`, `watching`), by `main` in each `cli.py`, or by the HTTP endpoints in `app/api/`. Write each one as `# Guarantee: <one English sentence>` right before the test that holds it. The contents of `examples/mansion/`, the look of the frontend (checked by eye), screen behavior checked by hand, type checks, and the behavior of external libraries themselves are not guarantees.

- Before adding, changing or removing a guarantee, put the English sentence and its Japanese translation in the issue's 保証 section and get the user's approval
- After editing the comments, regenerate `docs/guarantees.md` with `python3 .claude/scripts/guarantees.py list --write`. Do not edit it by hand
- Before committing, run `gh issue view <N> --json body --jq .body | python3 .claude/scripts/guarantees.py changed --approved` and ask the user about every guarantee it reports, because none of them was approved. If you touched a test without changing its promise, list the guarantee with the reason under `- 触れただけの保証:` in the issue's 保証 section. Without an issue, run `changed` alone
