---
id: implementation-round2-010-tests-miss-late-claude-md-check
title: CLAUDE.md の確認を書き込みの後へ移すなど、4 通りの壊し方を自動テストが検出しない
status: in-progress
created: 2026-12-29 23:17:40
updated: 2026-12-29 23:50:28
severity: minor
reviewer: worker-high
---

# CLAUDE.md の確認を書き込みの後へ移すなど、4 通りの壊し方を自動テストが検出しない

## 対象

- `tests/test_lifecycle.py`：2934 行（`_next_version_source()`）、3481 行（`test_upgrade_stops_before_writing_if_claude_md_cannot_be_replaced`）
- `tests/test_daily_scripts.py`：4212 行（`test_paths_are_recorded_as_ids`）、5407 行（`test_own_skill_left_unsynced_is_reported`）
- 比較基点：`2b93cad`

## 指摘内容と根拠

今回の修正に加えた自動テストを、修正した箇所を壊して確かめた。  
32 通りのうち 27 通りは検出した。検出しなかった 5 通りのうち、1 通りは引用符のない `- #x` という要素だけに影響するため、除く。  
残りの 4 通りをまとめて壊した写しでは、`tests.test_daily_scripts`・`tests.test_lib`・`tests.test_lifecycle` の 229 件がすべて通った。

| 壊した内容 | 実際の影響 |
| :--- | :--- |
| `upgrade.py` の `CLAUDE.md` の確認を、配布元の内容へ置き換えた後（ステップ 3 の直前）へ移す | 更新が途中で残る（010 で直した問題が戻る） |
| `upgrade.py` の確認で、前後の空白と改行コードの違いを許さない | `CLAUDE.md` が CRLF か、末尾に改行がない導入先の更新が、新たに止まる |
| `update_frontmatter.py` の `--remove` で、アーカイブ済みの記録を探さない | アーカイブ済みの記録をパスで指定すると、外れないまま正常終了する |
| `_plan_skills_mirror_from_map()` で、読み込めないスキルの後の同期をやめる（`continue` を `break` にする） | 名前の順で後にあるスキルが、同期されない |

### 特に重要な 1 つ目の原因

テストが使う次の版（`_next_version_source()`）は、版の番号だけを変え、ほかのファイルを変えない。  
そのため、書き込みの後で停止しても差が出ず、「どのファイルも変わらない」という検査が通る。

配布元の `AGENTS.md` とスキルも変えた次の版で試した。

- **今の実装**：どのファイルも変えずに停止した。
- **壊した実装**：`AGENTS.md` と `aico-review` の `SKILL.md` が、書き換わったまま残った。

### 影響と根拠

- 今の実装は、4 通りのどれも正しく動く。後の変更で壊れても気づけないことが問題のため、`minor` とした。
- 仕様書（`08.adoption-and-migration.md` 251 行）は、`CLAUDE.md` の確認を「書き込む前に」行うと定める。

### 直す案

- **案 1（推奨）**：4 つともテストを加える。1 つ目は、次の版で `AGENTS.md` の管理ブロックとスキルの内容も変える。2 つ目は、CRLF と末尾の改行がない `CLAUDE.md` で更新できることを確かめる。残りの 2 つは、既存のテストに場合を加える。弱点は、テストの時間が数秒延びることである。
- **案 2**：1 つ目だけを加える。最も影響の大きいものは防げるが、残りは検出できないままである。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 前回直した問題が、後の変更で戻っても気づけないため、直す。
  - 案 1 を採る。4 つともテストを加える。テストの時間が数秒延びることは受け入れる。

## 修正内容

<!-- 実施した修正の概要と関連コミットを記録する -->

## 独立再確認結果

<!-- 独立コンテキストでの再確認結果、実行環境、未確認事項を記録する -->
