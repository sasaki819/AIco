---
id: 001-impact-analysis
title: 改行コード保持・CLAUDE.md マーカー共存・影響箇所の調査メモ
created: 2026-12-31 15:03:24
updated: 2026-12-31 19:55:00
---

# 改行コード保持・CLAUDE.md マーカー共存・影響箇所の調査メモ

## 概要

[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md) にもとづく計画策定および計画レビュー指摘（`planning-round1-001`〜`005`）への対応として、実機検証結果・改行コード保持方式・`CLAUDE.md` 共存仕様・変更対象を実物照合のうえで整理した。

## 内容

### 1. Claude Code 実機検証（AC 2）の要約

- ローカル環境の `claude` CLI（`2.1.358 (Claude Code)`）を用い、2026-12-31 18:06 JST に AC 2 の実機検証を完了した（詳細は第 6 節）。
- `<!-- AICO:BEGIN -->` / `@AGENTS.md` / `<!-- AICO:END -->` 形式が LF 末尾追記・CRLF 先頭追記・`CLAUDE.local.md` 共存のいずれでも展開・読込されることを実証した。

### 2. 共存ファイルの改行コード保持（`AGENTS.md`・`.gitattributes`・`CLAUDE.md`）

| ファイル | 現行の改行破壊箇所（実物行番号） | 修正方針 |
| :--- | :--- | :--- |
| `installer/install.py` | L442-453 (`_write_text_atomic`)・L649, L688 (`read_text`)・L784-808（強制 LF 化） | `read_bytes().decode("utf-8")`＋`\r\n\|\n\|\r` 厳密行分割＋`_write_bytes_atomic` でマーカー外を一切変更せず保持する |
| `installer/upgrade.py` | L517-528 (`_write_text_atomic`)・L612-621, L626, L665-682・L1372, L1401 (`read_text`)・L1402, L1473 | 同上（standalone・stdlib-only 制約を維持し、`_lib/` と同アルゴリズムの軽量ヘルパーを自己完結配置する） |
| `template/management/scripts/_lib/fs.py` | L48-56 (`read_text_utf8`)・L65-126 (`write_text_atomic`、L75-89 比較部) | `preserve_eol: bool = False` オプションを追加し、生改行読込・生バイト比較と原子的書込に対応する |
| `template/management/scripts/_lib/markers.py` | L49 (`validate_markers`)・L195 (`trim_override_body`)・L247-279 (`_replace_block`)・L282 (`replace_managed_block`)・L306 (`validate_hash_managed_markers`) | `split_lines_strict()` による厳密行分割を共用し、改行保持版の `managed` ブロック追記・置換・除去・マーカー外空判定を追加する |
| `template/management/scripts/_lib/agents_sync.py` | L27 (`CLAUDE_MD_EXPECTED`)・L40-49 (`SyncPlan`)・L303・L326-329・L1077-1104・L1204-1212 | `CLAUDE.md` 書込のみ `preserve_eol=True` を適用し、マーカー外の改行コードを保持する |

- **新規挿入部の改行コード方針**：マーカー外テキストが純 CRLF（`\r\n` を含み、単独 `\n`・単独 `\r` を含まない）なら新規挿入部（連結空行・マーカーブロック内）も `\r\n` とし、LF・混在・単独 CR・改行なし・空なら `\n` とする。
- **共通化範囲**：`_lib/fs.py`・`_lib/markers.py` をスクリプト側で共用し、`installer/install.py`・`installer/upgrade.py` には standalone 制約を守った同等ヘルパーを配置して `tests/test_lib.py` で一致検証する。

### 3. `CLAUDE.md` マーカー共存管理の技術比較と採用案

| 論点 | 採用案（推奨） | 根拠・代替案との比較 |
| :--- | :--- | :--- |
| **既存独自 `CLAUDE.md` への追記位置** | 末尾追記 | `AGENTS.md`（`install.py:788-789`）・`.gitattributes`（`install.py:799-801`）と統一でき、既存冒頭見出しを崩さない |
| **手書き `@AGENTS.md` 検出と通知区分** | `_lib/markdown_links.py:13` の `FENCE_RE` と HTML コメント除外を用い単独行 `^[ ]{0,3}@(?:\./)?AGENTS\.md[ \t]*$` を検出、通知は **`OK`（`notices` 案内付き）** | `WARN` にすると `doctor --strict` が恒久失敗し非干渉方針に反するため、`OK`＋`notices` 案内とする |
| **BOM の扱い** | `CLAUDE.md`・`.gitattributes` は一律 `reject_bom=True`、`AGENTS.md` は `reject_bom=False`（先頭マーカーを隠す BOM のみ拒否） | 現行実装・既存テスト（`install.py:645-660, 666`・`upgrade.py:1384-1392`・`_lib/agents_sync.py:329`・`doctor.py:635`・`test_lifecycle.py:224-237, 3791-3797`）と整合する |
| **`claude` 無効時の異常 `CLAUDE.md`** | マーカー破損のみ `ERROR`、非 UTF-8・BOM・symlink／dir は保護＋`WARN` | `claude` 未使用の導入先を止めない非干渉原則と整合する（`claude` 有効時は全異常を fail-closed `ERROR` とする） |
| **`doctor.py` Cat 3・4・5 の重複回避** | `SyncPlan.claude_md_errors` を分離し、Cat 3（未存在・種別・非 UTF-8・BOM）・Cat 4（同期ドリフト・無効時保護 `WARN`）・Cat 5（有効／無効共通のマーカー破損）へ 1 原因 1 カテゴリで分担 | 現行の Cat 3／Cat 4 重複エラー（`doctor.py:622-647, 865`）を解消しつつ、`sync_agents.py` / `init.py` の fail-closed 停止は維持できる |
| **未使用 `template/CLAUDE.md`** | **削除**し `_lib/agents_sync.py` 定数へ一元化 | コード・テスト参照 0 件の未使用ファイルであり、3 行固定文字列の原本別管理は過剰コストとなる |

### 4. ドキュメント変更対象（実物行番号）

- **`template/AGENTS.md`**：L19（`CLAUDE.md` をマーカー内限定へ更新、40 行上限・リンク 1 件制約を厳守）
- **`docs/02.policy/`**：`06.agent-and-skills.md`（L39-40）・`08.adoption-and-updates.md`（L32 任意整合）
- **`docs/03.spec/`**：
  - `01.directory-and-naming.md`（L21 `CLAUDE.md` 概要・L50-51 共存説明・L108-109 所有領域表・L126 範囲外の保全）
  - `05.agent-config.md`（L19 ツール一覧表・L54 `CLAUDE.md` 共存仕様・L83 ツール無効化時の除去／保護仕様）
  - `07.scripts.md`（L49, L56, L71, L115, L244, L346, L359-360, L361 `sync_agents.py` JSON `data["notices"]` 追加および `init.py` 出力契約・L501-503, L522 読込不可表 `CLAUDE.md` を `3` 単独へ更新・L525, L589）
  - `08.adoption-and-migration.md`（L32 `template/CLAUDE.md` 削除・L119 `install.py` `CLAUDE.md` 事前検証・L122 解説・L124 `.gitattributes` 末尾追記時の改行保持化・L126・L177-178 所有領域表・L252-253 `upgrade.py` 事前検証・L256 `.gitattributes` 置換／追記時の改行保持化・L268・L284, L286 テスト仕様表）
- **`docs/04.user-guide/` および `template/management/01.manual/`（バイト完全一致維持）**：
  - `04.user-guide.md`（L207-210 FAQ `Q3` を新仕様向けに改定［`Q3` 番号を削除して繰り上げないこと］、L227 `Q6` 共存補足、L273 `Q8` 番号維持）
  - `01.getting-started.md`（L16, L97 任意整合）
- **文書整合テスト制約（`tests/test_user_guide.py`）**：`FORBIDDEN_TERMS`（`tests/test_user_guide.py:32`）不使用、ソフト改行末尾スペース 2 個、箇条書き `- ` 統一（L1046）、FAQ `Q3`・`Q8` 番号維持、`template/AGENTS.md` 40 行以内・リンク 1 件固定。

### 5. 影響テスト一覧

- **`tests/test_lifecycle.py`**：
  - `test_install_names_the_cause_and_the_fix_of_unusable_context_files`（L170-237）：独自 `CLAUDE.md` の通過・非変更、非 UTF-8／BOM／マーカー破損／symlink／dir 停止と新案内文、および `AGENTS.md` BOM・改行保持の更新
  - `test_install_custom_management_root_and_all_conflict_guards`（L239-331）：Guard 3 の独自 `CLAUDE.md` 衝突停止を新仕様（通過＋`init` 共存＋`claude` 無効化時マーカーのみ除去）へ更新
  - `test_install_root_gitattributes_lifecycle_and_guards`（L2505-2586、特に **L2533-2548**）：既存 CRLF `.gitattributes` の LF 化アサートを反転し、マーカー外 CRLF 保持＋挿入部 `\r\n` を検証
  - `test_upgrade_root_gitattributes_lifecycle_and_guards`（L2616-2728）：CRLF・混在改行 `.gitattributes` 置換時の改行保持を追加
  - `test_upgrade_stops_before_writing_if_claude_md_cannot_be_replaced`（L3798-3843）および **L3791-3797**：`AGENTS.md` マーカー前 BOM 保持回帰（L3791-3797）を維持したまま、独自記述付き `CLAUDE.md` の通過・共存移行、非 UTF-8／BOM／破損マーカー／symlink／dir の事前停止（`claude` 無効時はマーカー破損のみ停止、`tools` 不正型事前停止含む）へ更新
  - 新規境界テスト：`install.py` の独自 `CLAUDE.md`／旧版 1 行通過・既導入マーカー停止・symlink／dir 停止、`upgrade.py` の `claude` 有効時 symlink／dir 事前停止および無効時マーカー破損のみ停止、`AGENTS.md` / `.gitattributes` の純 CRLF・混在・最終行改行なし・単独 `\r` 保持テストを追加
- **`tests/test_daily_scripts.py`**：
  - `test_optional_skills_regression_empty_subdir_and_init_prevalidation`（L1436-1508）：Finding 002-B（独自 `CLAUDE.md` 共存許可・異常時事前停止）を更新
  - `test_skill_overlay_review_regressions`（L1763-1880、特に L1807）：`_sync_warn_remediation` 新文言への整合を更新
  - `TestDoctorUnreadableFiles`（L5934-5999, L6069-6128）：`claude_md` 異常が Cat 3 のみに報告されること（Cat 4 重複なし）および新修復案内文への整合を更新
  - 新規テスト：`CLAUDE.md` 新規作成・旧版自動移行・独自記述追記（LF／CRLF 保持）・手書き `@AGENTS.md` 検出（`sync_agents.py` 通常／`--check` および `init.py` の `data["notices"]`、`doctor.py --strict` 通過）・`claude` 無効化 3 分岐（空削除・本文保持除去・独自保護）・Cat 3/4/5 重複なし（未存在・symlink／dir・非 UTF-8／BOM・マーカー破損・ドリフト）を追加
- **`tests/test_lib.py`**：
  - `split_lines_strict()`（`\x0b`/`\x0c`/`\u2028` 非分割・単独 `\r`・最終行改行なし）、改行保持ブロック追記・置換・除去（末尾／先頭／中間／連続空行 1 本限定／空白のみ行保持／単独 `\r` 最終行改行なし）、`read_text_utf8` / `write_text_atomic` の `preserve_eol=True`、手書き `@AGENTS.md` 検出境界（未閉じフェンス・単一／複数行 HTML コメント・4 スペース以上／タブ除外）の単体テストを追加
  - **`_lib/markers.py` と `installer/install.py`・`installer/upgrade.py` の改行保持・厳密行分割・マーカー検証ヘルパーの一致検証テスト**を追加
- **`tests/test_user_guide.py`**：
  - 箇条書き `- ` 統一（L1046）、`FORBIDDEN_TERMS` 不使用、`template/AGENTS.md` 40 行以内・リンク 1 件、FAQ `Q3`・`Q8` 番号維持、`docs/04.user-guide/` と `template/management/01.manual/` のバイト完全一致を確認

### 6. Claude Code 実機検証結果（AC 2・2026-12-31 18:06 JST）

- **検証環境**：`claude` CLI `2.1.358 (Claude Code)`、独立した一時 Git リポジトリ配下で `claude -p --no-session-persistence --tools "" -- <prompt>` を実行（`--model` 未指定＝アカウント既定モデル、ツール無効化により起動時コンテキスト展開のみを測定）。

| ケース | ファイル構成・改行 | 認識されたトークン | 判定 |
| :--- | :--- | :--- | :--- |
| `control_no_import`（陰性対照） | `CLAUDE.md`（`@AGENTS.md` なし・LF）＋`AGENTS.md` | `CTRL_CLAUDE_TOKEN_111` のみ | OK（`@AGENTS.md` なしでは `AGENTS.md` 不読込） |
| `tail_lf` | 独自本文の末尾にマーカー＋`@AGENTS.md`（LF） | `TAIL_CLAUDE_TOKEN_333`<br>`TAIL_AGENTS_TOKEN_444` | OK（双方を展開・認識） |
| `head_crlf` | 先頭にマーカー＋`@AGENTS.md`＋独自本文（CRLF） | `HEAD_CLAUDE_TOKEN_555`<br>`HEAD_AGENTS_TOKEN_666` | OK（CRLF でも双方を展開・認識） |
| `marker_with_local` | 末尾マーカー付き `CLAUDE.md`＋`AGENTS.md`＋`CLAUDE.local.md` | `LOC_CLAUDE_TOKEN_777`<br>`LOC_AGENTS_TOKEN_888`<br>`LOC_LOCAL_TOKEN_999` | OK（3 ファイルすべて展開・認識） |

## 結論・残件

- HTML コメントマーカー（`<!-- AICO:BEGIN -->` / `@AGENTS.md` / `<!-- AICO:END -->`）は Claude Code 実機で LF・CRLF・`CLAUDE.local.md` 共存のいずれでも確実に展開されることを実証した。
- 計画レビュー指摘 5 件（`planning-round1-001`〜`005`）の照合結果を本メモおよび [plan.md](../plan.md) へ反映した。
- 残件は独立再確認および設計・実装工程への進行である。
