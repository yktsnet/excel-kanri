[🇬🇧 English](usage.md) | [🇯🇵 日本語](usage.ja.md)

# Usage

自分の様式に差し替えて、実際の業務で使えるようにするまでの設定をまとめる。最後に API と CLI の一覧を置く。

## 自分の様式に差し替える

書類の種類ごとに、Excel の様式と YAML の対応表を1組用意する。

```yaml
# mapping/入居申込.yaml
template: ../templates/入居申込.xlsx   # この YAML から見た場所
fields:
  氏名: B3
  部屋番号: B5
  保証人: 別紙!C4                     # 別のシートは「シート名!セル」
```

| 対応表の中身 | 画面での現れ方 |
|---|---|
| ファイル名（`入居申込`） | 書類の種類の名前 |
| `fields` の項目名と順番 | フォームの入力欄（すべて必須）と、一覧の列 |

`examples/mansion/` の `mapping/` と `templates/` の中身を差し替えるか、`MAPPING_DIR` で別の場所を指定する。Docker で動かしているときは、差し替えたあとに `docker compose up -d --build` でビルドし直す。

書き込みの結果は、アプリを動かさずに `template_fill` の CLI で確かめられる。

## 業務で使う前に設定する

同梱の `docker-compose.yml` はデモ用である。業務で使う前に、次の点を直す。

| 設定 | デモの状態 | 直し方 |
|---|---|---|
| `DEMO_MODE` | `true`。パスワードが公開されている利用者が登録される | `false` にし、新しいデータベースで始める |
| `JWT_SECRET` | 公開されている値 | `openssl rand -hex 32` などで作った値にする |
| `DB_PATH` | コンテナの中にあり、コンテナを作り直すと記録が消える | volume の中のパスにする |
| 共有フォルダ | clone した場所の `shared/` | Samba などで共有したフォルダを `/app/shared` に割り当てる |

ほかの環境変数は [`.env.example`](../.env.example) にある。

### 利用者を追加する

利用者は、アプリと同じ環境で次の Python コードを実行して追加する。`role` は `viewer` か `editor` にする。

```python
from app.db import db_session, init_db
from app.security import hash_password

init_db()
with db_session() as conn:
    conn.execute(
        "INSERT INTO users (email, hashed_password, role) VALUES (?, ?, ?)",
        ("name@example.com", hash_password("<パスワード>"), "editor"),
    )
```

### Windows で共有フォルダを試す

WSL2 で動かし、エクスプローラーから `\\wsl.localhost\` 以下の `shared/` に保存する。WSL2 の中のフォルダなら Windows からの保存も検知されるので、Samba を用意しなくても試せる。

## API

ログイン以外は `Authorization: Bearer <token>` が要る。

| 操作 | 権限 | エンドポイント |
|---|---|---|
| ログイン | なし | `POST /api/auth/login` |
| 書類の種類と項目の一覧 | `viewer` / `editor` | `GET /api/documents/types` |
| 書類の作成（Excel と PDF） | `editor` | `POST /api/generate` |
| フォームで作った書類の一覧 | `viewer` / `editor` | `GET /api/documents` |
| PDF の一覧（共有フォルダを含む） | `viewer` / `editor` | `GET /api/files` |
| PDF の取得 | `viewer` / `editor` | `GET /api/pdf/{path}` |
| フォームで作った書類の検索 | `viewer` / `editor` | `GET /api/search?q=...` |

## CLI

`packages/` の2つはアプリを使わずに単独でも動く。

`template_fill` は対応表と JSON のデータから Excel を作る。

```bash
python -m packages.template_fill mapping.yaml data.json -o out.xlsx
```

![template_fill のデモ](../packages/template_fill/demo.gif)

`watch_convert` はフォルダを監視し、書き換えが止まったファイルごとにコマンドを実行する。

```bash
python -m packages.watch_convert shared/ --exec 'echo converted: {src}'
```

![watch_convert のデモ](../packages/watch_convert/demo.gif)
