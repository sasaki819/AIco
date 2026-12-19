---
id: 001-agy-subagent-verification
title: 正規 agy（1.5.20）サブエージェント実機検証記録
created: 2026-12-04 02:14:07
updated: 2026-12-04 02:14:30
---

# 正規 agy（1.5.20）サブエージェント実機検証記録

## 概要

正規 Antigravity CLI（`agy` 1.5.20）に対し、一時ディレクトリ（`/tmp` 配下、`git init` 済み）で `.agents/agents/*.md` を配置して検証し、`subagent` / `mainAgent` / `tools` の有無による一覧露出・起動可否・取得ツール集合・ティア指定（`flash` / `flash_lite`）の実挙動を確定した。  
詳細は [作業計画](../plan.md) および [チケット本体](../index.md) を参照する。

## 内容

### 1. 検証環境と対象定義

* **実行コマンド**: `agy`（1.5.20）、`--add-dir <tmpdir>`、`--model gemini-4-neon-low`
* **検証パターン**:
  * `w-omitted`: `model: flash` のみ指定（`subagent` / `mainAgent` / `tools` をすべて省略）
  * `w-subonly`: `model: flash`、`subagent: true`、`mainAgent: false`（`tools` を省略）
  * `w-sub-cli`: `model: flash`、`subagent: true`、`mainAgent: false`、`tools: [read_file, edit_file, write_file, run_command, manage_task, search_web]`（インライン配列）
  * `w-sub-ide`: `model: flash_lite`、`subagent: true`、`mainAgent: false`、`tools: [view_file, write_to_file, replace_file_content, list_dir, grep_search, find_by_name, run_command]`（IDE 系ツール名）
  * `w-yaml-block`: `model: flash_lite`、`subagent: true`、`mainAgent: false`、`tools` に同じ 6 ツールを YAML ブロック配列（`  - <tool>`、`dump_frontmatter` と同一出力形式）で記述

### 2. 実機確認結果

* **一覧登録（`agy --add-dir <tmpdir> agents` および `Available subagents`）**:
  * `w-omitted` は `agy agents`（メインエージェント候補一覧）に混入したうえで、`Available subagents` にも現れた（`mainAgent` 省略時の既定値が `true` のため）。
  * `subagent: true` と `mainAgent: false` を両方指定した `w-subonly`・`w-sub-cli`・`w-sub-ide`・`w-yaml-block` は、`agy agents` から除外されつつ `Available subagents` のみに表示された。
* **`invoke_subagent` 実行および取得ツール集合**:

| 定義名 | `model` ティア | `tools` 指定 | 実機で宣言されたツール集合 | 編集・コマンド可否 |
| :--- | :--- | :--- | :--- | :--- |
| `w-omitted` | `flash` | 省略 | `read_file`, `search_web`, `send_message`, `manage_task`, `schedule`, `generate_image`, `call_mcp_tool`, `list_resources`, `read_resource`, MCP Docs ツール | **不可**（`edit_file`・`write_file`・`run_command` なし） |
| `w-sub-cli` | `flash` | CLI 6 種（インライン配列） | `read_file`, `edit_file`, `write_file`, `run_command`, `manage_task`, `search_web`, `send_message`, MCP 系ツール | **可**（6 ツールすべて有効） |
| `w-sub-ide` | `flash_lite` | IDE 7 種（インライン配列） | `read_file`, `write_file`, `edit_file`, `run_command`, `manage_task`, `send_message`, MCP 系ツール | **可**（CLI 名へ変換されたが `search_web` なし・`list_dir`/`grep_search`/`find_by_name` は増加せず） |
| `w-yaml-block` | `flash_lite` | CLI 6 種（YAML ブロック配列） | `read_file`, `edit_file`, `write_file`, `run_command`, `manage_task`, `search_web`, `send_message`, MCP 系ツール | **可**（インライン配列と同一動作） |

### 3. 外部 ACP ハーネス（参考照合）

* 現行の Happier ACP セッション（`agy_acp_server.par` 1.3.0 + `localharness_external`）は `.agents/agents/` を探索せず、ティア解決も `PlatformClient is nil` で失敗し、`inherit` のみ動作する（元議事録 [20261204-015540-discussion-antigravity-subagent-compat](../../../../02.discussions/20261204-015540-discussion-antigravity-subagent-compat.md) 参照）。

## 結論・残件

* **確定事項**:
  * Antigravity 用 `.agents/agents/worker-{high,middle,low}.md` の frontmatter は、`subagent: true`、`mainAgent: false`、および `tools: [read_file, edit_file, write_file, run_command, manage_task, search_web]`（YAML ブロック配列出力）を付与する。
  * `tools` 省略時は `agy` が読み取り専用ツールセットへ制限するため、必須出力とする。
  * 役割別の編集可否はフロントマターで一律削減せず、親セッションからの 5 項目委譲プロンプト（変更可否）で制御する。
  * Antigravity Desktop GUI 上での視認・起動は CLI 環境のため未検証事項として区別する（`agy` 1.5.20 CLI の組み込みガイドとも仕様が一致していることは確認済み）。
