# Structure

## Three layers

- `packages/`: general-purpose modules. They do not depend on app and contain no domain vocabulary (condominium, move-in, etc.). External dependencies (Gotenberg, paths, time) are injected as arguments
- `app/`: FastAPI + React. The web app assembled from packages (also general-purpose)
- `examples/mansion/`: example application. Condominium management template Excel files, YAML mappings and seed data live only here

## Directory layout (planned)

```
excel-kanri/
├── packages/               # general-purpose modules (never import app)
│   ├── template_fill/      # YAML mapping + data -> xlsx via openpyxl
│   │   ├── mapping.py      # load and validate mapping YAML
│   │   ├── fill.py         # fill the template
│   │   ├── cli.py          # python -m packages.template_fill (VHS demo target)
│   │   └── demo.tape       # VHS demo script
│   └── watch_convert/      # directory watch -> run (injected) converter
│       ├── watcher.py      # file watching with watchdog + debounce
│       ├── cli.py          # python -m packages.watch_convert (VHS demo target)
│       └── demo.tape
├── tests/                  # unit tests for packages/ (pytest; mirrors src)
├── app/                    # Python backend (FastAPI)
│   ├── main.py             # entry point, router registration
│   ├── gotenberg.py        # Gotenberg client (converter injected into packages)
│   ├── indexer.py          # SQLite FTS5 index management (route A)
│   └── api/                # FastAPI routers
│       ├── auth.py         # POST /api/auth/login, GET /api/auth/me
│       ├── generate.py     # POST /api/generate (document generation; editor only)
│       ├── files.py        # GET /api/files (file list)
│       ├── pdf.py          # GET /api/pdf/{path} (PDF streaming)
│       └── search.py       # GET /api/search (FTS5 search)
├── frontend/               # React + Vite
│   ├── src/
│   │   ├── components/
│   │   └── api/
│   └── dist/               # build output (gitignored)
├── examples/
│   └── mansion/            # condominium management example (fictitious forms only; no real templates)
│       ├── templates/      # template Excel per document type
│       ├── mapping/        # field -> cell mapping per document type (YAML)
│       └── seed/           # seed data for DEMO_MODE
├── generated/              # route A output (.xlsx / .pdf; gitignored)
├── shared/                 # route B shared folder (watched by watchdog; gitignored)
├── docker-compose.yml      # app + Gotenberg (one-command DEMO_MODE startup)
├── requirements.txt
├── package.json
└── .env.example
```

## Data flow

### Route A (Web UI -> automatic document generation)

1. An employee submits the document type and input fields from the Web UI
2. FastAPI records the data in SQLite
3. `packages.template_fill` fills values into the template Excel per the YAML in `examples/mansion/mapping/` -> saves `.xlsx` to `generated/`
4. Gotenberg converts it to `.pdf`, saved to `generated/`
5. Web UI -> `GET /api/files` -> list -> `GET /api/pdf/{path}` -> PDF preview and print

### Route B (shared folder -> automatic PDF update)

1. From an employee's Windows PC -> place and save Excel files in the `shared/` folder (via Samba in production)
2. `packages.watch_convert` detects the change (`IN_CLOSE_WRITE`)
3. The injected converter (Gotenberg client) updates the `.pdf` automatically (same name, overwritten)
4. Web UI -> `GET /api/files` -> list -> `GET /api/pdf/{path}` -> PDF preview and print
