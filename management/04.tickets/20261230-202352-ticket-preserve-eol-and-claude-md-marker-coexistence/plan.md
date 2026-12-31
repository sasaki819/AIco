# 作業計画

## 合意した仕様

[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md) および調査メモ [001-impact-analysis.md](notes/001-impact-analysis.md) にもとづき、以下を仕様とする。

### 1. 共存ファイルのマーカー外改行コード保持（`AGENTS.md`・`.gitattributes`・`CLAUDE.md`）

- **厳密行分割ヘルパー**：`_lib/markers.py` に `split_lines_strict(text: str) -> list[tuple[str, str]]`（改行を `\r\n|\n|\r` のみに限定し `(line_body, eol)` を返す）を新設し、`validate_markers()`・`validate_hash_managed_markers()`・`find_forbidden_marker_lines()`・`_find_h1_lines_outside_fences()`・手書き `@AGENTS.md` 走査・追記／置換／除去のすべてで共用する。
- **`_lib/fs.py` の `preserve_eol` 契約**：
  - `read_text_utf8(path, *, reject_bom=False, preserve_eol=False)`：`preserve_eol=True` 時は `read_bytes().decode("utf-8")` 相当で `\r\n`・`\r`・`\n` を正規化せず生文字列を返し、`reject_bom=True` 時は `\xef\xbb\xbf` 検出で `UnreadableFileError` を送出する。
  - `write_text_atomic(path, content, *, ..., preserve_eol=False)`：`preserve_eol=True` 時は改行正規化を行わず `content.encode("utf-8")` を生成し、既存ファイルの `read_bytes()` との生バイト一致比較・原子的書込を行う。
- **ファイル別 BOM 契約**：
  - `AGENTS.md` は `reject_bom=False` とし、先頭行の `<!-- AICO:BEGIN -->` を隠す BOM のみ拒否し、マーカー前本文付きの先頭 BOM バイト（`\xef\xbb\xbf`）は保持する。
  - `.gitattributes` および `CLAUDE.md` は一律 `reject_bom=True` とする（ただし `claude` 無効時の `CLAUDE.md` BOM は非干渉優先で触らず保護＋`WARN`）。
- **挿入部 EOL 決定ルール**：追記時は既存全体、置換時は `outside = before + after` に改行があれば `outside`、改行がなければ元ファイル全体を対象とし、対象が純 CRLF（`\r\n` を含み、単独 `\n`・単独 `\r` を含まない）なら `insert_eol = "\r\n"`、LF・混在・単独 CR・改行なし・空なら `insert_eol = "\n"` とする。
- **追記境界仕様**：
  - 空または空白のみファイル（`split_lines_strict()` 全行で `line_body.strip() == ""`）はブロック単体を `insert_eol` で結合し末尾に `insert_eol` を付けて出力する。
  - 本文ありファイルは既存行の `line_body` と `eol` を一切改変せず、空行判定は完全空行 `line_body == ""` とする（空白のみ行 `"   \n"` は空行とみなさず、改変せず保持した直後に連結空行 1 本を挿入する）。
  - 既存最終行に改行がない場合（単独 `\r` を含む既存テキストで最終要素 `eol == ""` の場合を含む）は既存最終行を改変せず直後に `insert_eol` を 1 つ補い、続けて連結空行 1 本とブロックを追記する。
  - 既存末尾が完全空行でなく最終行改行が単独 `\r`（`last_eol == "\r"`）かつ `insert_eol == "\n"` の場合は、連結空行を `"\r"` として `\r` と `\n` の CRLF 融合および連結空行欠落・除去後往復非保持を防ぐ。
  - 既存末尾に完全空行（`line_body == ""`）が 1 本以上ある場合は、追加の連結空行を挟まずブロックを追記する。
- **置換境界仕様**：
  - マーカー外（`before` / `after`）は 1 バイトも変更せず保持する。
  - 置換ブロックの各行（`begin`・内側・`end`）は `insert_eol` で結合し、元の `end` 行の末尾改行が非空なら `insert_eol`、空（EOF で改行なし）なら `""` を付与する。
- **除去境界仕様（`claude` 無効時）**：
  - マーカー破損判定は `validate_markers()` 全体対象とする。
  - マーカー外が空白・改行のみ（`pre + post` 全行で `line_body.strip() == ""`）ならファイルごと削除する。
  - マーカー外に本文がある場合、末尾配置（`post` に本文なし）は直前（`pre` 末尾）の完全空行（`line_body == ""`）を最大 1 本、先頭配置（`pre` に本文なし）は直後（`post` 先頭）の完全空行を最大 1 本、中間配置（`pre`・`post` 双方に本文あり）は直前の完全空行を最大 1 本（直前に完全空行がなければ直後の完全空行を最大 1 本）のみ除去し、連続空行は 1 本限定・空白のみ行は保持・残存最終行の改行コードは保持する。
- **共通化範囲**：`_lib/fs.py`・`_lib/markers.py` をスクリプト側で共用し、`installer/install.py`・`installer/upgrade.py` は standalone・stdlib-only 制約を維持して同等アルゴリズムの軽量ヘルパーを自己完結配置し、`tests/test_lib.py` で一致検証する。

### 2. `CLAUDE.md` の `sync_agents.py` によるマーカー共存管理とモジュール間契約

- **管理ブロック**：`<!-- AICO:BEGIN -->` / `@AGENTS.md` / `<!-- AICO:END -->` の 3 行形式とする（新規作成・旧版移行時は UTF-8 BOM なし・LF）。
- **`SyncPlan` とモジュール間契約**：
  - `SyncPlan`（`_lib/agents_sync.py`）に `notices: list[str]`（情報通知）および `claude_md_errors: list[str]`（`collect_errors=True` 時に `doctor.py` Category 分担へ渡す `CLAUDE.md` 異常）を追加する。
  - 既存関数 `apply_sync()`・`check_sync_drift()`・`diagnose_sync()` の戻り値タプル型は既存呼び出し元の後方互換維持のため変更せず、`plan_sync()` は `collect_errors=False` 時に `plan.errors`・`plan.skill_md_errors`・`plan.claude_md_errors` のいずれかが非空なら `AicoError` を送出する。
  - `apply_sync()` の書込ループでは `preserve_eol = (path == ctx.repo_root / "CLAUDE.md")` 判定により `CLAUDE.md` のみ `preserve_eol=True` を適用する（`SyncPlan.writes` の `list[tuple[Path, str]]` 型は変更しない）。
  - `sync_agents.py`（通常・`--dry-run` は既存 `plan` を参照し、`--check` は `plan_sync(ctx, only=args.only, collect_errors=False)` と `_plan_to_drifts(ctx, plan)` を用いて `plan.notices` を取得）および `init.py`（既存の `sync_plan` を参照）は、JSON `data["notices"]`（常に `list[str]`、空時 `[]`）およびテキスト出力（`notices` 非空時に案内行を出力）を返し、`status` は `warnings` がある場合のみ `"warn"`（手書き `@AGENTS.md` のみなら `"ok"`）とする。
- **手書き `@AGENTS.md` 検出境界**：
  - `_lib/markdown_links.py:13` の `FENCE_RE` を共用し、未閉じコードフェンスは EOF まで除外する。
  - 単一行および複数行 HTML コメント `<!-- ... -->` 内を除外する。
  - `split_lines_strict()` 後の `line_body`（コメント除外後）に対して `^[ ]{0,3}@(?:\./)?AGENTS\.md[ \t]*$` を判定し、4 スペース以上およびタブ始まりのインデントコードブロックを除外する。
- **`claude` 有効時の判定順と挙動**：
  - **種別異常（`is_symlink()` または `exists() and not is_file()`）・非 UTF-8・BOM・マーカー破損**：fail-closed（`ERROR`）で停止する（`collect_errors=True` 時は `plan.claude_md_errors` へのみ格納し `plan.writes` へ積まない）。
  - **未存在**：マーカー付き 3 行で新規作成する。
  - **`managed` ブロックあり**：ブロック内を `@AGENTS.md` に同期し、マーカー外の本文と改行コードを保持する。
  - **マーカーなし＋旧版 AIco 生成物（`text.strip() == "@AGENTS.md"`）**：マーカー付き 3 行へ自動移行する。
  - **マーカーなし＋手書き `@AGENTS.md` あり**：自動追記をスキップして `plan.notices` へスキップ案内を追加する（`doctor.py` は `OK` 扱いとし `--strict` を落とさない）。
  - **マーカーなし＋上記以外の独自記述**：既存本文と改行コードを保持したまま末尾へマーカーブロックを追記する。
- **`claude` 無効時の挙動**：
  - **未存在**：何もしない。
  - **マーカー破損（`validate_markers()` エラーあり）**：`ERROR` で停止する（`collect_errors=True` 時は `plan.claude_md_errors` へのみ格納し `plan.writes` / `plan.deletes` へ積まない）。
  - **種別異常（symlink／ディレクトリ）・非 UTF-8・BOM**：`claude` 未使用の導入先を止めないよう触らず保護し `WARN` を出す。
  - **旧版 AIco 生成物（`text.strip() == "@AGENTS.md"`）またはマーカーあり＋マーカー外が空（空白・空行のみ）**：ファイルごと削除する（0 バイト `CLAUDE.md` 残留による `AGENTS.md` スキップを防止）。
  - **マーカーあり＋マーカー外に本文あり**：上記「除去境界仕様」に従ってマーカーブロックと連結空行のみを除去し、本文と改行コードを保持して書き戻す。
  - **マーカーなし独自 `CLAUDE.md`**：触らず無警告（`OK`）で保護する。

### 3. `doctor.py`・`install.py`・`upgrade.py` の整合と未使用 `template/CLAUDE.md` 削除

- **`doctor.py` Category 3 の種別判定順**：`claude` 有効時の `CLAUDE.md` 検査では `claude_md.is_symlink()` と `claude_md.exists() and not claude_md.is_file()` を `is_file()` より先に判定し、破損 symlink やディレクトリの誤報告および有効 symlink の通過を防ぐ。
- **`doctor.py` Category 3・4・5 の 1 原因 1 カテゴリ分担**：
  - `plan_sync()` で `CLAUDE.md` に種別異常・非 UTF-8・BOM・マーカー破損がある場合は `plan.claude_md_errors` へのみ記録して `plan.writes` / `plan.deletes` へ積まず、`diagnose_sync()` では `CLAUDE.md` 未存在（`not exists() and not is_symlink()`）時の新規作成 write ドリフトを除外して Category 3 との重複を防ぐ。
  - Category 5 の `CLAUDE.md` 検査は `not is_symlink() and is_file()` かつ `read_text_utf8(..., reject_bom=True, preserve_eol=True)` 成功時のみ `validate_markers()` を実行し、読込不可・BOM・種別異常時は Category 3・4 との重複報告を避けてスキップする。
  - `_sync_warn_remediation`（`doctor.py:420-421`）を `claude` 無効時の種別異常・非 UTF-8・BOM 保護 `WARN` 向け案内に更新し、`docs/03.spec/07.scripts.md:522` の `CLAUDE.md` 担当カテゴリを `3` 単独へ更新する。

| `claude` 設定 | `CLAUDE.md` の状態 | Category 3 | Category 4 | Category 5 |
| :--- | :--- | :--- | :--- | :--- |
| **有効** | 未存在 | `ERROR`（未存在） | なし（write ドリフト除外） | なし |
| **有効** | symlink／ディレクトリ等 | `ERROR`（種別異常） | なし（`claude_md_errors` 分離） | なし |
| **有効** | 非 UTF-8・BOM・読込不可 | `ERROR`（読込／BOM） | なし（`claude_md_errors` 分離） | なし |
| **有効** | マーカー破損 | 通過 | なし（`claude_md_errors` 分離） | `ERROR`（マーカー破損） |
| **有効** | マーカー正常・ブロック一致／手書き `@AGENTS.md` あり | 通過 | `OK` | `OK` |
| **有効** | ブロック不一致・旧版 1 行・マーカー未追記の独自本文 | 通過 | `ERROR`（同期ドリフト） | `OK` |
| **無効** | 未存在／マーカーなし独自本文（手書き有無不問） | 対象外 | `OK` | `OK` |
| **無効** | symlink／ディレクトリ・非 UTF-8・BOM・読込不可 | 対象外 | `WARN`（保護警告） | なし（スキップ） |
| **無効** | マーカー破損 | 対象外 | なし（`claude_md_errors` 分離） | `ERROR`（マーカー破損） |
| **無効** | マーカーあり（要削除／要除去）・旧版 1 行 | 対象外 | `ERROR`（同期ドリフト） | `OK` |

- **`install.py` 事前検証**：
  - `AGENTS.md`・`CLAUDE.md`・`.gitattributes` とも `is_symlink() or (exists() and not is_file())` を `is_file()` より先に検査する。
  - 既存の独自 `CLAUDE.md`（旧版 `@AGENTS.md` 1 行・空行差・CRLF 含む）は無変更で通過させて後続 `init` へ委ねる不変条件を保ち、symlink／ディレクトリ・非 UTF-8・BOM・マーカー破損・既導入 `<!-- AICO:BEGIN -->` ありの場合のみ fail-closed で停止する。
- **`upgrade.py` 事前検証**：
  - `cur_manifest` に `"tools"` が存在し `not isinstance(cur_tools, list)` または要素に非文字列を含む場合は Step 2 書き込み前に `UpgradeError` で停止する（`"tools"` 欠損時は `[]` 扱い）。
  - `AGENTS.md`・`CLAUDE.md` とも `is_symlink() or (exists() and not is_file())` を `is_file()` より先に検査する。
  - `_strip_override_block_for_upgrade()` から `AICO:OVERRIDE:END` 以降テキスト禁止ルールを切り離した汎用マーカー検証ヘルパー `_validate_html_markers()`（`\r\n|\n|\r` 厳密行分割使用）を切り出し、`CLAUDE.md` 事前検証と共用する。
  - `claude` 有効時は symlink／ディレクトリ・非 UTF-8・BOM・マーカー破損で事前停止し（独自記述・旧版 1 行は共存移行対象として許容通過）、`claude` 無効時は通常ファイルかつ UTF-8 BOM なしで読込できた場合に限りマーカー破損のみ事前停止する。
- **エラー案内文の刷新**：`install.py`・`upgrade.py`・`_lib/agents_sync.py`・`doctor.py` に残る旧案内（「`AGENTS.md` のマーカー外へ移し削除」）を、原因別（UTF-8 BOM なし保存・マーカー修復・symlink／非ファイル解消・既導入時は `tools/aico update`）の新仕様案内文へ刷新する。
- **未使用 `template/CLAUDE.md`**：コード・テスト参照 0 件のため削除し、`_lib/agents_sync.py` 定数へ一元化する。

### 4. Claude Code 実機検証（AC 2・検証済み）

- 2026-12-31 18:06 JST に Claude Code `2.1.358`（`--tools ""` でツール無効化、既定モデル）にて陰性対照・末尾追記 LF・先頭追記 CRLF・`CLAUDE.local.md` 共存の 4 ケースを検証し、マーカー内 `@AGENTS.md` が確実に展開・読込されることを確認済みである（詳細：[001-impact-analysis.md](notes/001-impact-analysis.md)）。

## ステップ一覧

- [x] 1. Claude Code 実機でマーカー内 `@AGENTS.md` の展開動作を確認する（2026-12-31 検証済み）
- [x] 2. 未使用の `template/CLAUDE.md` を削除し、ポリシー・仕様書（`01`, `05.agent-config.md:83`, `07.scripts.md:361,522`, `08.adoption-and-migration.md:124,256` 含む）・ガイド／マニュアル（`04.user-guide.md` FAQ `Q3`・`Q8` 番号維持）・`template/AGENTS.md` を更新する
- [x] 3. `installer/install.py`・`installer/upgrade.py` に `AGENTS.md`（BOM 保持含む）・`.gitattributes` のマーカー外改行コード保持、symlink／非ファイル先行検査・`tools` 型検証・`_validate_html_markers()` 切り出し・新 `CLAUDE.md` 事前検証・新案内文を実装する
- [x] 4. `_lib/fs.py`（`preserve_eol`）・`_lib/markers.py`（`split_lines_strict`・改行保持ブロック操作）・`_lib/agents_sync.py`（`SyncPlan.notices`/`claude_md_errors`・手書き `@AGENTS.md` 検出・`CLAUDE.md` 共存／除去）・`sync_agents.py`・`init.py`・`doctor.py`（Cat 3/4/5 分担・`_sync_warn_remediation`）を実装する
- [x] 5. `tests/`（`test_lifecycle.py`・`test_daily_scripts.py`・`test_lib.py`・`test_user_guide.py`）の既存テスト更新と新規境界テスト・ヘルパー一致検証テストを追加する
- [x] 6. 独立レビューおよび Linux・Windows 11（管理者／通常権限）での全自動テスト通過と `tools/aico doctor --strict` 通過を確認する

## 検証方針

- **Claude Code 実機検証（完了）**：`claude -p --no-session-persistence --tools ""`（既定モデル）で陰性対照・末尾追記 LF・先頭追記 CRLF・`CLAUDE.local.md` 共存の 4 ケースを実行し、マーカー内 `@AGENTS.md` 展開と独自記述・`CLAUDE.local.md` の同時読込を確認済みである。
- **単体・ヘルパー一致検証（`tests/test_lib.py`）**：`split_lines_strict()`（`\x0b`/`\x0c`/`\u2028` 非分割含む）、追記・置換・除去境界（空白のみ行保持・連続空行 1 本限定・単独 `\r` 最終行改行なし・残存 EOL 保持）、`preserve_eol=True` の `read_text_utf8` / `write_text_atomic`、手書き `@AGENTS.md` 検出境界（未閉じフェンス・単一／複数行 HTML コメント・4 スペース以上／タブ除外）、および `_lib/markers.py` と `installer/install.py`・`installer/upgrade.py` ヘルパーの一致検証を追加する。
- **導入・更新検証（`tests/test_lifecycle.py`）**：`L2533-2548` の期待値反転（既存 CRLF `.gitattributes` 保持＋`\r\n` 挿入）および `L3791-3797`（`AGENTS.md` マーカー前 BOM 保持回帰）維持のうえ、`install.py` の独自 `CLAUDE.md`／旧版 1 行通過・既導入マーカー停止・symlink／dir 停止、`upgrade.py` の `claude` 有効時 symlink／dir 事前停止・無効時マーカー破損のみ停止・`tools` 不正型事前停止、および `AGENTS.md` / `.gitattributes` 改行保持境界（純 CRLF・混在・最終行改行なし・単独 `\r`）を検証する。
- **日次・診断検証（`tests/test_daily_scripts.py`）**：`CLAUDE.md` 新規作成・旧版移行・独自追記・手書き `@AGENTS.md` 検出（`sync_agents.py` 通常/`--check` および `init.py` の `data["notices"]`、`doctor.py --strict` 通過）・`claude` 無効化 3 分岐・Cat 3/4/5 重複なし（未存在・symlink／dir・非 UTF-8/BOM・マーカー破損・ドリフト）と新 `_sync_warn_remediation` 整合を検証する。
- **ガイド・Markdown 検証（`tests/test_user_guide.py`）**：`L1046` 箇条書き `- ` 統一、`FORBIDDEN_TERMS` 不使用、`template/AGENTS.md` 40 行上限・リンク 1 件、FAQ `Q3`・`Q8` 番号維持、`docs/04.user-guide/` と `template/management/01.manual/` のバイト完全一致を確認する。
- **全環境実行確認**：Linux および Windows 11（管理者権限・`gsudo -i Medium` 通常権限）で `python3 -m unittest discover -s tests -v` 全件通過および `tools/aico doctor --strict` 通過を確認する。
- **独立レビュー**：計画・実装の各節目で独立コンテキストの `worker-high` によるレビューおよび再確認を実施する。

## 判断ログ

- **追記位置と新規挿入部 EOL（2026-12-31）**：既存共存ファイル（`AGENTS.md`・`.gitattributes`）との統一性から末尾追記とし、マーカー外が純 CRLF なら新規挿入部も `\r\n`・それ以外は `\n` とすることで CRLF 統一ファイルでの改行混在とべき等性崩れを同時に防ぐ。
- **手書き `@AGENTS.md` 通知区分と契約（2026-12-31）**：正当な共存運用で `doctor --strict` が落ちないよう `OK` 扱いとしつつ、既存関数タプル互換を壊さず `SyncPlan.notices` と `sync_agents.py` / `init.py` の `data["notices"]`・テキスト出力で案内する。
- **AC 6 および ADR §5 の `claude` 無効時異常の例外解釈（2026-12-31）**：AC 6（および ADR §5 表「異常時（fail-closed）」）の `claude` 無効化時における人間合意済み解釈として、マーカー破損のみ `ERROR` とし、非 UTF-8・BOM・シンボリックリンク／ディレクトリは `claude` 未使用の導入先資産を止めない非干渉原則を優先して保護＋`WARN` とする（ADR 本体は統合ブランチ責務のため不変更とし、`index.md` AC 6 へ補足する）。
- **未使用 `template/CLAUDE.md`（2026-12-31）**：参照 0 件のデッドファイルを残さず削除し、3 行固定ブロックを `_lib/agents_sync.py` 定数へ一元化する。
