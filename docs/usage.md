[🇬🇧 English](usage.md) | [🇯🇵 日本語](usage.ja.md)

# Usage

How to swap in your own templates and set things up for real work, followed by a list of the API and CLIs.

## Swapping in your own templates

For each document type, prepare one Excel template and one YAML mapping.

```yaml
# mapping/move-in.yaml
template: ../templates/move-in.xlsx   # relative to this YAML file
fields:
  applicant_name: B3
  room_number: B5
  guarantor: Sheet2!C4                # "sheet name!cell" for another sheet
```

| In the mapping | On the screen |
|---|---|
| File name (`move-in`) | Name of the document type |
| Names and order in `fields` | Inputs on the form and columns in the table. All are required |

Replace the contents of `mapping/` and `templates/` in `examples/mansion/`, or point `MAPPING_DIR` to another location. With Docker, rebuild afterwards with `docker compose up -d --build`.

You can check the filled result without running the app, using the `template_fill` CLI.

## Settings before real use

The included `docker-compose.yml` is for the demo. Change the following before using it for real work.

| Setting | In the demo | Change |
|---|---|---|
| `DEMO_MODE` | `true`; users with publicly known passwords are registered | Set it to `false` and start with a new database |
| `JWT_SECRET` | A publicly known value | Use a generated value, for example from `openssl rand -hex 32` |
| `DB_PATH` | Inside the container, so records are lost when the container is recreated | Use a path in a volume |
| Shared folder | `shared/` in your clone | Mount a folder shared with Samba or similar at `/app/shared` |

The other environment variables are in [`.env.example`](../.env.example).

### Adding a user

Run this Python code in the same environment as the app. Set `role` to `viewer` or `editor`.

```python
from app.db import db_session, init_db
from app.security import hash_password

init_db()
with db_session() as conn:
    conn.execute(
        "INSERT INTO users (email, hashed_password, role) VALUES (?, ?, ?)",
        ("name@example.com", hash_password("<password>"), "editor"),
    )
```

### Trying the shared folder on Windows

Run the app in WSL2 and save to `shared/` under `\\wsl.localhost\` from Explorer. Saves from Windows are detected as long as the folder is inside WSL2, so you can try it without setting up Samba.

## API

Everything except login needs `Authorization: Bearer <token>`.

| Operation | Role | Endpoint |
|---|---|---|
| Log in | None | `POST /api/auth/login` |
| List document types and their fields | `viewer` / `editor` | `GET /api/documents/types` |
| Create a document (Excel and PDF) | `editor` | `POST /api/generate` |
| List documents made with the form | `viewer` / `editor` | `GET /api/documents` |
| List PDFs, including the shared folder | `viewer` / `editor` | `GET /api/files` |
| Get a PDF | `viewer` / `editor` | `GET /api/pdf/{path}` |
| Search documents made with the form | `viewer` / `editor` | `GET /api/search?q=...` |

## CLI

The two modules in `packages/` also work on their own, without the app.

`template_fill` creates an Excel file from a mapping and JSON data.

```bash
python -m packages.template_fill mapping.yaml data.json -o out.xlsx
```

![template_fill demo](../packages/template_fill/demo.gif)

`watch_convert` watches a folder and runs a command for each file once its saves settle.

```bash
python -m packages.watch_convert shared/ --exec 'echo converted: {src}'
```

![watch_convert demo](../packages/watch_convert/demo.gif)
