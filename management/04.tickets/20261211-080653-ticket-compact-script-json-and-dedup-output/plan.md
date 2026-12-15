# 作業計画

## 合意した仕様

### 1. `_lib/cli.py`・全機能スクリプトおよび `installer/` のコンパクト JSON・`--pretty` 仕様

* **既定のコンパクト JSON**：`_lib/cli.py` の `emit_result()` における `--json` 出力を、既定で 1 行コンパクト JSON（`json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"`）へ変更する。
* **`--pretty` オプションの追加**：`_lib/cli.py` の `add_common_args()` に `--pretty`（`action="store_true"`）を追加し、全 17 機能スクリプトへ一括提供する。
* **`--pretty` 単独指定時の挙動**：`--pretty` は人間向けの整形 JSON（`indent=2`）出力オプションとし、`--json` 未指定で単独指定された場合も暗黙に JSON 出力を有効化する。
  * `emit_result(..., pretty=False)` は `as_json or pretty` で JSON 出力モードとし、`pretty=True` のときのみ `indent=2`、それ以外は `separators=(",", ":")` で出力する。
  * `run_cli()` の例外時判定も `"--json" in argv or "--pretty" in argv` とし、`--pretty` 指定時は例外 JSON も整形出力する。
  * `init.py` の対話モード判定（`interactive`）に `and not args.pretty` を追加し、`--pretty` 単独指定で対話待ちに入らないようにする。
  * `update.py` の `_delegate()` は `args.as_json or args.pretty` 時にターゲット側 `installer/upgrade.py` へ `--json`（および `args.pretty` 時は `--pretty`）を転送する。
* **`installer/` の統一（standalone・stdlib-only 維持）**：`docs/03.spec/08.adoption-and-migration.md` の共通スキーマ原則に合わせ、`installer/install.py`・`installer/upgrade.py` の `_emit()` も既定を 1 行コンパクト JSON（`separators=(",", ":")`）とし、`--pretty`（単独指定でも JSON 整形出力）に対応する。`install.py` の `if args.run_init:` 分岐も `if args.as_json or args.pretty:` へ変更して内部で `init.py --json` を実行し、全 `_emit()` 呼出箇所へ `pretty=args.pretty` を渡して非対話で整形 JSON を統合出力する。

### 2. `doctor.py --json` の二重出力解消と初期 `worker_models` 未設定 WARN の集約

#### `worker_models` 未設定 WARN の集約（`_lib/manifest.py`）

* `validate_manifest()` において、有効ツールの `worker_models` 未設定項目（初期状態で最大 21 件：`model` 12 件＋`effort` 9 件）をツール別内訳付きの **1 件の WARN** へ集約する。
* メッセージ例：`worker_models に未設定項目が 21 件あります（claude: 6, codex: 6, antigravity: 3, copilot: 6。空欄のまま各ツールの既定モデルで動作します）`
* 未設定項目が 1 箇所以上あれば WARN 1 件となるため、`doctor.py --strict` の終了コード判定（未設定あり → `1`、全項目設定済み → `0`）は従来どおり維持される。
* `init.py` の `validate_manifest()` 連携も同一の集約 WARN を受け取るため、初期セットアップ時の過剰な警告展開も同時に解消される。

#### `doctor.py --json` の二重出力解消と `--all-checks`

* **既定 `--json` スキーマ**：
  * トップレベル `warnings` / `errors`（`[カテゴリ] メッセージ` 形式）を唯一のメッセージ配列とし、既定の `--json` では `data.checks` を省略して二重出力を解消する。
  * `data` は `{"strict": bool, "summary": {"ok": int, "warn": int, "error": int}}` を基本とする。
  * 非空の `remediation` を持つ `WARN` / `ERROR` 項目が 1 件以上ある場合のみ `data.remediations`（`{"[カテゴリ] メッセージ": "修復手順", ...}`）を出力し、問題なし時および全問題項目の `remediation` が空の時はキーごと省略する（`if remediations:`）。
* **`--all-checks` オプション（`doctor.py` 専用・任意）**：従来の `OK` を含む全検査項目配列 `data.checks`（`category` / `level` / `message` / `remediation`）が必要な人間・CI 向けに、`--all-checks` 指定時のみ `data.checks` を出力する。
* **`summary` 整合性**：`summary.ok` は内部実施した全 `OK` 項目数を計上し、`summary.warn == len(warnings)` および `summary.error == len(errors)` を常に保つ。
* **人間向けテキスト出力（`--json` / `--pretty` なし）**：従来どおり全カテゴリの `OK` / `WARN` / `ERROR` と修復案内を表示する（`worker_models` は集約後の 1 件を表示する）。
* **`installer/upgrade.py` 連携**：Step 5 の `doctor.py --json` 結果読込で `data.remediations` を優先参照し、旧版互換フォールバックとして `data.checks` も読み込めるようにする。

### 3. 更新系 3 スクリプトの重複削減・スリム化

| スクリプト | 廃止・削減する冗長出力 | スリム化後の `data` 構造 |
| :--- | :--- | :--- |
| `sync_agents.py` | ・`--check` 時の `data.drifts`（`errors` と重複）<br>・通常／`--dry-run` 時の `data.changed`・`data.deleted`（`changed_files` と重複） | ・`--check` 時：`{"only": str, "check": true, "drift_count": int}`<br>・通常／`--dry-run` 時：`{"only": str, "dry_run": bool, "changed_count": int, "deleted_count": int}` |
| `update_changed_files.py` | 既定 `--json` の `data.entries` 全件展開（実内容は対象チケット `index.md` へ出力済み） | 既定：`{"base_branch": str, "current_branch": str, "includes_uncommitted": bool, "count": int, "counts": {"A": int, "M": int, "D": int, "R": int}, "dry_run": bool}`（0 件時を含め `counts` は常に `A`/`M`/`D`/`R` の全 4 キーを初期値 `0` で固定出力し、`sum(counts.values()) == count` とする）<br>※`--dry-run` 時または `--verbose` 指定時のみ `data.entries` を含める（0 件時は `"entries": []`） |
| `update_frontmatter.py` | `data.frontmatter` の全キー展開（未変更キー・トップレベル `id` 重複を含む） | `{"kind": str, "dry_run": bool, "updated_fields": {変更キー: 更新後値, ...}}`（`--file` 対象記録の更新前後差分［欠損キーへの `--set-null` 等による新規付与 `k not in old_data or old_data[k] != new_data[k]` を含む］のみをスキーマ順で出力。変更なし時は `{}`。双方向同期・`--supersedes` による対向記録の変更はトップレベル `changed_files` で確認する） |

### 4. 関連仕様書・マニュアルの更新範囲

* **仕様書（`docs/03.spec/`）**：
  * `docs/03.spec/07.scripts.md`：2.1 節（`--json` コンパクト化・`--pretty` 共通オプション）、4.3 節（`update_frontmatter.py`・`update_changed_files.py`）、4.4 節（`sync_agents.py`）、5 節（`doctor.py` の `worker_models` 集約・二重出力整理・`--all-checks`）、6.2 節（必須検証項目）を更新する。
  * `docs/03.spec/08.adoption-and-migration.md`：`install.py`・`upgrade.py` のコンパクト JSON・`--pretty` 対応および `upgrade.py` の `doctor` 連携記述を更新する。
* **マニュアル（`docs/04.user-guide/`・`template/management/01.manual/`）**：`worker_models` の `WARN` 言及箇所に矛盾がないか確認し、更新が必要な場合は両ディレクトリの完全一致を維持する。

### 5. 対象外（スコープ外）

* ルート直下の運営領域（`management/`・`.agents/` 等）への直接改造（リリース前に `tools/aico.sh update --source .` で自己適用する）。
* `archive_record.py` など AC 3 指定外スクリプトの固有 `data` スキーマ変更（`_lib/cli.py` 経由のコンパクト JSON 化・`--pretty` 対応のみ自動適用する）。
* 共通トップレベル 7 キー（`status` / `id` / `path` / `changed_files` / `warnings` / `errors` / `data`）自体の廃止・改名。

## ステップ一覧

* [x] 関連仕様書（`docs/03.spec/07.scripts.md`・`08.adoption-and-migration.md`）および必要箇所のマニュアル（`docs/04.user-guide/`・`template/management/01.manual/`）を更新する
* [x] `template/management/scripts/_lib/cli.py` を既定 1 行コンパクト JSON＋`--pretty`（単独指定含む）対応へ更新し、全 17 機能スクリプトへ `pretty=args.pretty` を連携する（`init.py` 対話判定・`update.py` 委譲含む）
* [x] `template/management/scripts/_lib/manifest.py` の `worker_models` 未設定 WARN を 1 件へ集約し、`doctor.py` の既定 `--json` スリム化（`remediations` 導入・`checks` 省略）および `--all-checks` オプションを実装する
* [x] `template/management/scripts/sync_agents.py`・`update_changed_files.py`（`--verbose` 含む）・`update_frontmatter.py` の `--json` 出力をスリム化する
* [x] `installer/install.py`（`--init` 併用時含む全 `_emit()` への `pretty=args.pretty` 引渡しと `args.as_json or args.pretty` 分岐）・`installer/upgrade.py` の `_emit()` を既定 1 行コンパクト JSON＋`--pretty` へ統一し、`upgrade.py` の `doctor` 修復案内読込を `remediations` 優先（`checks` フォールバック）へ更新する
* [x] 既存テスト（`tests/test_daily_scripts.py`・`tests/test_lifecycle.py`）の JSON スキーマ依存箇所を更新し、コンパクト JSON・`--pretty`・`worker_models` 集約 WARN・`doctor --all-checks`・更新系 3 スクリプトの新規テストを `tests/test_lib.py`・`tests/test_daily_scripts.py`・`tests/test_lifecycle.py` へ追加する
* [x] `python3 -m unittest discover -s tests -v`（Linux）および Windows 11 検証 VM（`ssh win11`：管理者権限＋`gsudo -i Medium` 一般権限）で全件通過を確認する

## 検証方針

### 自動テスト観点

* **ユニット（`tests/test_lib.py`）**：
  * `emit_result` の既定 1 行コンパクト JSON（改行なし単一行・`separators=(",", ":")`）・`pretty=True` 時の `indent=2` 整形・`as_json=False, pretty=True` 単独指定での整形 JSON 出力。
  * `validate_manifest` の初期 `worker_models` 未設定が 1 件の WARN へ集約され、全ツール別件数内訳を含むこと、一部設定時は残件数のみになること、全設定時は WARN 0 件になること。
* **日次スクリプト・診断（`tests/test_daily_scripts.py`）**：
  * 各スクリプトの `--json` が 1 行コンパクト JSON、`--pretty`（単独および `--json --pretty`）が複数行整形 JSON、エラー時（`run_cli`）も同様に動作すること。
  * `doctor.py --json` が既定で `data.checks` を含まず、非空 `remediation` を持つ問題項目がある場合のみ `data.remediations` を含み（問題なし時および `remediation` 空のエラーのみ時はキーごと省略）、`summary.warn == len(warnings)`・`summary.error == len(errors)` が成立し、`--all-checks` 指定時のみ `data.checks` 全件が出力されること。
  * `doctor.py --strict` が初期 `worker_models` 未設定時に集約 WARN 1 件で終了コード `1`、全設定時に `0` となること。
  * `sync_agents.py` の `changed_count`/`deleted_count`/`drift_count`、`update_changed_files.py` の既定 `entries` 省略＋`count`/`counts`（変更 0 件時の全 4 キー `0` 固定・`--dry-run`/`--verbose` 時 `entries == []`・Rename 発生時の `R` 計上を含む）、`update_frontmatter.py` の `updated_fields` 差分出力（欠損キーへの `--set-null` 含む・変更なし時 `{}`・双方向／`--supersedes` 対向変更時の `changed_files` 反映を含む）。
* **導入・アップグレード（`tests/test_lifecycle.py`）**：
  * `install.py`（`--init --pretty` 単独指定時の非対話統合整形 JSON 出力を含む）・`upgrade.py`・`update.py` の `--json`（1 行コンパクト）および `--pretty`（整形・`update.py` からの転送）動作。
  * `upgrade.py` Step 5 で `doctor.py --json` の `remediations` から修復案内が正しく表示されること。
* **文書整合（`tests/test_user_guide.py`）**：`docs/04.user-guide/` と `template/management/01.manual/` の完全一致・リンク・Markdown 構造チェック全件通過。

### 対象環境

* **Linux（Ubuntu）**：`python3 -m unittest discover -s tests -v` を実行し、全件通過を確認する。
* **Windows 11 検証 VM（`ssh win11`・`C:\Users\sasaki\data\aico`）**：作業内容を転送して管理者権限および通常ユーザー権限（`gsudo -i Medium`）で `uv run -m unittest discover -s tests -v` を実行し、検証後に作業ツリーと一時ファイルをクリーンな状態へ戻す（既知のシンボリックリンク権限スキップがある場合は実測結果を記録する）。

## 判断ログ

* **`--pretty` 単独指定で JSON 整形出力を有効化**：人間が整形 JSON を確認したい際に `--json --pretty` の 2 フラグを強制せず、無効果による混乱も防ぐため、`--pretty` 単独でも整形 JSON を出力する仕様とした。
* **`installer/` もコンパクト JSON＋`--pretty` へ統一**：`docs/03.spec/08.adoption-and-migration.md` の共通スキーマ整合および `update.py` から `upgrade.py` へのオプション透過転送の一貫性を保つため、`install.py`・`upgrade.py` も揃える方針とした。
* **`doctor.py` は `data.remediations`＋`--all-checks` を採用**：既定の `--json` から `data.checks` を外すことで `warnings`/`errors` との二重出力と正常時 `OK` 9 件展開を同時に解消しつつ、修復手順の欠落を `data.remediations` で防ぎ、全項目一覧が必要な用途は `--all-checks` で維持する。
* **`update_changed_files.py` の `--dry-run` / `--verbose` 例外**：実実行時は `index.md` へ一覧が書き込まれるため JSON からは `entries` を省略するが、`--dry-run`（ファイル未更新）および `--verbose` 明示時のみ `entries` を含めることで確認性を維持する。
