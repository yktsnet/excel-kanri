[🇬🇧 English](README.md) | [🇯🇵 日本語](README.ja.md)

# excel-kanri

[![CI](https://github.com/yktsnet/excel-kanri/actions/workflows/ci.yml/badge.svg)](https://github.com/yktsnet/excel-kanri/actions/workflows/ci.yml)

いま使っている Excel の様式を変えずに、Web フォームからの書類作成、PDF への変換、過去の書類の検索を加えるツールキット。clone して、自分の様式に差し替えて使う。

![デモ: ログイン、書類の作成、PDF の表示、検索](docs/app-demo.gif)

## Why

あるマンション管理会社では、契約書を作るたびに前の Excel をコピーし、名前や部屋番号を1件ずつ打ち直していた。入退去が重なる春には、この作業が集中する。過去の書類は、フォルダを1つずつ開いて探していた。

書類作成の専用サービスに移れば打ち直しは減る。ただ、使い慣れた様式と画面が変わると、覚え直す手間のせいで使われなくなり、元のやり方に戻りやすい。そこで様式も Excel での書き方もそのまま残し、裏側の作業だけを自動にした。

| | Excel だけの運用 | excel-kanri を加えたあと |
|---|---|---|
| 書類を作る | 前の書類をコピーして、1件ずつ打ち直す | フォームに入力すると、いまの様式に書き込まれて PDF もできる |
| Excel で書き続けたい人 | 保存してから PDF に書き出す | 共有フォルダに保存すると、PDF ができる |
| 過去の書類を探す | フォルダを1つずつ開く | フォームで作った書類は表で並び、検索もできる。共有フォルダの書類は PDF の一覧から選ぶ |

## How it works

```mermaid
flowchart TD
    A(["👤 フォームで作る人"]) ==>|項目を入力| API["FastAPI"]
    B(["👤 Excel で書く人"]) ==>|保存| Shared[/"📂 共有フォルダ"/]
    API --> DB[("🗄️ SQLite<br/>記録と検索")]
    API -->|様式に書き込む| Xlsx["📊 Excel"]
    Shared -->|保存を検知| GB
    Xlsx --> GB{{"Gotenberg<br/>PDF に変換"}}
    GB --> PDF["📄 PDF"]
    PDF --> Web["🖥️ Web で一覧・表示・印刷"]
    DB --> Web
```

書類の作り方は2つある。どちらで作った書類も PDF になり、同じ画面に並ぶ。

- **フォーム（ルートA）**: 入力した項目を SQLite に記録し、様式の Excel に書き込んで PDF にする
- **共有フォルダ（ルートB）**: 保存された Excel を検知し、同じ場所に同じ名前の PDF を作る。保存し直すと PDF も更新される

## Quick Start

[Docker](https://www.docker.com/products/docker-desktop/) があれば、架空の様式とデータで一通り試せる。

```bash
docker compose up -d --build
```

http://localhost:8000 を開き、`editor` のタブからログインする。認証情報は入力済みになっている。共有フォルダは、clone した場所の `shared/` に Excel を保存すると試せる。

自分の様式への差し替え方と、実際の業務で使う前の設定は [docs/usage.ja.md](docs/usage.ja.md) にある。

## Tech Stack

| 区分 | 技術 | 選んだ理由 |
|---|---|---|
| API | Python / FastAPI | Excel への書き込み（`openpyxl`）とフォルダの監視（`watchdog`）を、同じ言語で書ける |
| 画面 | React + Vite + TypeScript、Tailwind CSS | ビルドした画面を FastAPI が配信するので、別の Web サーバーが要らない |
| 記録と検索 | SQLite + FTS5 | 1つのファイルで記録と全文検索の両方を賄える |
| PDF への変換 | Gotenberg（Docker コンテナ） | LibreOffice をアプリのサーバーに入れずに、HTTP で変換を頼める |
| 認証 | JWT | セッションの保存先を別に持たずに済む |

## Design Decisions

- **様式を作り直さない**: いまの Excel に、項目とセルの対応表を足すだけで使う
- **書類の作り方を2つ残す**: フォームを使わない人は、今まで通り Excel で書いて保存する
- **Web で見せるのは PDF だけにする**: Excel のダウンロード機能は置かず、記録と書類が食い違わないようにする
- **検索はキーワードまでにする**: 過去の書類を探す用途には足りる
- **業種ごとの違いを1か所にまとめる**: 様式と対応表を差し替えれば、ほかの業種の書類にも使える

それぞれの理由と、この構成でできないことは [docs/design-decisions.ja.md](docs/design-decisions.ja.md) にある。

## Scope

Excel の様式で書類を作る運用が回っていて、その様式を変えたくない事業所を対象にする。次のものは含まない。

- サーバーへの導入手順と、Samba などの共有フォルダの設定
- 利用者を管理する画面
- 共有フォルダに保存した書類の全文検索

## Development

Docker を使わずに動かすときは、次の手順を使う。Nix の利用者は、`python -m venv` と `pip install` の代わりに `nix-shell` を使える。

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
npm install

uvicorn app.main:app --reload   # API :8000
npm run dev                     # 画面 :5173
```

PDF への変換には Gotenberg も要る（`docker run --rm -p 3000:3000 gotenberg/gotenberg:8`）。

```bash
python -m pytest     # テスト
npm run build        # 型チェックとビルド
```

変えてはいけない振る舞いは、人が承認してからテストの直前に `Guarantee:` コメントで書く。書き出した一覧が [docs/guarantees.md](docs/guarantees.md)（英語）である。開発の進め方は [sdlc-kit](https://github.com/yktsnet/sdlc-kit) に基づく。

## License

MIT
