# 作業計画

## 合意した仕様

### 1. 除外設定の配置（`template/management/scripts/.gitignore`）

* 配布テンプレートへ AIco 管理ファイルとして `template/management/scripts/.gitignore` を新規配置する（UTF-8・BOM なし・LF）。
* 導入先リポジトリルートの `.gitignore` には一切変更を加えない。
* 記載内容は以下のとおりとし、`__pycache__/` に加えて単体配置のバイトコードキャッシュも除外する。

```gitignore
# AIco-managed: ignore Python bytecode caches
__pycache__/
*.py[cod]
```

* `installer/install.py` および `installer/upgrade.py` はすでに `TEXT_LF_NAMES` に `.gitignore` を含み、`scripts/` 配下のファイルを LF 正規化して配置・ミラー同期する実装となっているため、新規導入（カスタム `--management-root` 指定を含む）および既存導入先の `tools/aico.{sh,bat} update` 実行時の双方で自動的に反映される。マイグレーションスクリプトは不要とする。

### 2. バイトコード生成の抑止（多層防御）

* **Python スクリプト側（主防御・全実行経路）**：`template/management/scripts/_launcher.py` および同配下の全 17 機能スクリプト（計 18 ファイル）において、`_lib` を import するより前に `sys.dont_write_bytecode = True` を設定する。これにより、`tools/aico.{sh,bat}` 経由だけでなく AI スキルからの `uv run <管理ルート>/scripts/*.py` 直接実行や `python3` / `py -3` 直接実行でも `__pycache__/`・`*.pyc` が生成されない。
* **ラッパー側（補助防御）**：`template/tools/aico.sh` に `export PYTHONDONTWRITEBYTECODE=1`、`template/tools/aico.bat` に `set "PYTHONDONTWRITEBYTECODE=1"` を追加する。
* **インストーラ／アップグレーダ側（補助防御）**：`installer/install.py` および `installer/upgrade.py` の冒頭（`import sys` 直後）にも `sys.dont_write_bytecode = True` を設定し、`upgrade.py` によるマイグレーション動的ロード時等におけるキャッシュ生成も抑止する。

### 3. `doctor.py` による Git 追跡済みキャッシュの診断対応

* **検査カテゴリ**：Category 3（`コンテキスト・配置構造`）へ組み込み、既存の `cat3_issue` フラグを共有する（正常時の `OK=9 / WARN=0 / ERROR=0` 構成を維持する）。
* **検出方法**：`is_git_available()` が真の場合に `git ls-files -z -- <management_root>/scripts` を実行し（非 Git リポジトリやコマンド失敗時は安全にスキップ）、追跡対象パスから `__pycache__` ディレクトリ配下または拡張子 `.pyc` / `.pyo` / `.pyd`（大文字小文字不問）に該当するファイルを抽出する。インデックスを対象とするため、コミット済みだけでなく初回コミット前の `git add` 済み状態も検知できる。
* **判定・出力**：1 件以上検出した場合は `WARN` を 1 件出力し、検出件数・代表パス（最大 3 件＋残件数）と、実測パスにもとづく具体的な修復コマンド（`git rm -r --cached <対象パス...>` で追跡を解除してコミットする案内）を提示する。

### 4. 仕様書・リリース整備（`v0.2.2`）

* [07.scripts.md](../../../../docs/03.spec/07.scripts.md) に `scripts/.gitignore`・バイトコード生成抑止・ラッパー環境変数・`doctor.py` Category 3 検査項目を反映し、[08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md) の整合を確認・補足する。
* パッチバージョン **`v0.2.2`** として配布元バージョン定数（`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py`）、`installer/migrations/README.md`、および [CHANGELOG.md](../../../../CHANGELOG.md)（`08.adoption-and-migration.md` 4.2 節の必須項目完備）を更新する。
* 開発ブランチ上では AIco 本体ルートの運営領域（`management/scripts/`・`tools/`・`management/aico-manifest.json` 等）を直接編集せず、`main` 統合後に `tools/aico.sh update --source .` によるドッグフーディング自己適用・検証を実施したうえで `v0.2.2` タグ発行・`latest` ブランチ fast-forward・公開確認を行う。

## ステップ一覧

* [x] `template/management/scripts/.gitignore` を新規作成する（UTF-8・BOM なし・LF）
* [x] `template/management/scripts/` 配下の全 18 Python ファイル、`template/tools/aico.{sh,bat}`、および `installer/{install,upgrade}.py` にバイトコード生成抑止を追加する
* [x] `template/management/scripts/doctor.py`（Category 3）に `<管理ルート>/scripts/` 配下の Git 追跡済み `__pycache__/`・`*.py[cod]` 検知（`WARN`＋修復コマンド案内）を実装する
* [x] 関連仕様書（`docs/03.spec/07.scripts.md`・必要に応じて `08.adoption-and-migration.md`）を更新する
* [x] 自動テスト（`tests/`）を追加する（除外設定の配置・カスタム管理ルート対応・ラッパー経由および直接実行でのキャッシュ非生成・`doctor` 追跡検知と解除後解消・`upgrade.py` による `.gitignore` 反映）
* [x] `v0.2.2` リリース準備（配布元バージョン更新・`installer/migrations/README.md`・`CHANGELOG.md` 更新）を実施し、Linux および Windows 11 VM（`core.autocrlf=true` フレッシュクローン、管理者権限＋`gsudo -i Medium` 一般権限）で全テストとアップグレード予行を検証する
* [x] 独立コンテキストワーカーによる実装レビュー（`aico-review`）を実施し、指摘がある場合は選別・修正・再確認を完了させる
* [x] 変更ファイル一覧更新・コミット・`main` 統合後、`tools/aico.sh update --source .` による自己適用、`doctor --strict` および Linux・Windows 11 VM 最終検証を経て、`v0.2.2` 注釈付きタグ発行・`latest` ブランチ fast-forward・`origin` push・GitHub ミラー反映確認・チケットクローズを行う

## 検証方針

* **自動テスト（Linux / Windows 11 VM）**：`uv run -m unittest discover -s tests -v` を Linux および Windows 11 VM（`core.autocrlf=true` のフレッシュクローン、管理者権限および `gsudo -i Medium` 一般権限）で実行し、全件通過（一般権限は既知のシンボリックリンク 2 件のみ `WinError 1314` skip）を確認する。
* **フィードバック再現シナリオ検証**：ルート `.gitignore` に `__pycache__/` を持たない新規 Git リポジトリ上で `install.py` → `tools/aico.{sh,bat} init` → `uv run management/scripts/create_ticket.py` 等を実行し、`<管理ルート>/scripts/` 配下に `__pycache__/` や `*.pyc` が一切生成されず、`git status --short --untracked-files=all` にキャッシュが混入しないことを検証する。
* **`doctor` 追跡済みキャッシュ検知検証**：`<管理ルート>/scripts/_lib/__pycache__/sample.cpython-313.pyc` 等を `git add -f` で追跡状態にしたリポジトリで `doctor.py --json` および `--strict` を実行し、Category 3 の `WARN` と `git rm -r --cached` 修復案内が出力され、追跡解除後に `WARN=0` へ回復することを検証する。
* **アップグレード予行検証（`v0.2.1` → `v0.2.2`）**：一時クローン上で既存導入先（`v0.2.1`・追跡済み `.pyc` あり）に対して `tools/aico.sh update --source .` を実行し、`scripts/.gitignore` の自動配置・スクリプト更新・`doctor` 警告検知を確認する。
* **独立コンテキストレビュー**：`aico-review` スキルにより親セッションとは独立したワーカーで差分・テスト・仕様書・`CHANGELOG.md` の実物照合レビューを実施する。

## 判断ログ

* **`scripts/.gitignore` の記載範囲**：`__pycache__/` のみではなく `*.py[cod]` も併記する。Python 実行環境によってはディレクトリ外の単体 `.pyc` 等が残るケースも防げるため。
* **Python 側とラッパー側の多層防御**：スキルは `uv run <管理ルート>/scripts/*.py` を直接呼ぶため Python 全 18 スクリプト冒頭での `sys.dont_write_bytecode = True` が必須であり、加えて `tools/aico.{sh,bat}` へ `PYTHONDONTWRITEBYTECODE=1` を設けることで子プロセスを含めた多層防御とする。
* **`doctor.py` の配置カテゴリ**：新規カテゴリを増やさず既存の Category 3（`コンテキスト・配置構造`）へ組み込む。配置ファイル・追跡状態の健全性検査として役割が一致しており、健全時の `OK=9 / WARN=0 / ERROR=0` 体系を崩さない。
* **マイグレーションスクリプト不要の判断**：`scripts/.gitignore` の配置は `upgrade.py` の `_mirror_tree` で自動同期される一方、導入先で既に Git 追跡されてしまった `.pyc` の追跡解除（`git rm --cached`）は Git インデックス操作を伴うため自動実行せず、`doctor` による `WARN` と具体的な修復コマンド案内に委ねる（`07.scripts.md` の破壊・Git 操作抑止原則に準拠）。
