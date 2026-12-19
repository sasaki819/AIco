---
id: implementation-round1-001-agents-sync-disabled-empty-subdir
title: 無効化オプショナルスキル配下に空サブディレクトリがあると1回の同期で削除が完了しない
status: done
created: 2026-12-05 01:21:18
updated: 2026-12-05 11:02:09
severity: major
reviewer: worker-middle (inherit/research)
---

# 無効化オプショナルスキル配下に空サブディレクトリがあると1回の同期で削除が完了しない

## 対象

* **ファイル**：`template/management/scripts/_lib/agents_sync.py`（L158-163, L317-337）
* **比較基点**：`655550f`

## 指摘内容と根拠

`_plan_optional_skills()` では、無効化されたオプショナルスキルディレクトリ `skill_dir` 配下にファイルが存在する場合に `plan.deletes.extend(existing_files)` のみを積み、`plan.delete_dirs` へ `skill_dir` を追加していない。  
そのため、`skill_dir` 配下にファイル（`SKILL.md` 等）と空サブディレクトリ（例：`references/`）が混在していると、`apply_sync()` はファイル削除後の `_cleanup_empty_dirs()` で `skill_dir.rmdir()` に失敗し、空ディレクトリが残存する。  
結果として直後の `sync_agents.py --check` / `doctor.py` でドリフト（`要削除: .agents/skills/<name>`）が再検出され、1 回の同期で収束しない（仕様 05 / 07 のべき等性要件に違反する）。

**推奨修正案**：無効化対象 `skill_dir` 配下にファイルがある場合も、空サブディレクトリを含めて `skill_dir` ごと 1 回の同期で確実に削除する（`--check` 出力・`deleted` リストの重複回避にも配慮すること）。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`・2026-12-05 人間承認）
* **理由**：無効化スキル配下に空サブディレクトリが混在すると 1 回の `sync_agents` で収束しない実バグであり、べき等性を保証するため修正する。

## 修正内容

* **修正概要**：`template/management/scripts/_lib/agents_sync.py` の `SyncPlan` に `cleanup_dirs` を追加し、無効化オプショナルスキル配下（`.agents/skills/`・`.claude/skills/`・`.github/skills/`）および無効ツール配下にファイルと空サブディレクトリが混在する場合でも、`_cleanup_empty_subtrees()` により 1 回の `apply_sync()` で空サブディレクトリごと完全削除されるよう修正した。あわせて `apply_sync()` に任意の事前計算済み `plan: SyncPlan | None = None` 引数を追加した。  
* **変更ファイル**：`template/management/scripts/_lib/agents_sync.py`、`tests/test_daily_scripts.py`  
* **検証結果**：Linux（Python 3.14.4）にて `tests/test_daily_scripts.py::TestDailyScriptsEndToEnd::test_optional_skills_regression_empty_subdir_and_init_prevalidation` を追加し、ファイル＋ネスト空サブディレクトリ混在および空サブディレクトリ単体の双方で 1 回の `sync_agents.py` 実行後にディレクトリ消滅・`sync_agents.py --check` 0 終了・`doctor.py` 0 エラーとなることを確認した（全 46 テスト OK）。  
* **関連コミット**：作業ブランチ `feature/20261204-220008-ticket-optional-skills-and-write-markdown` 上の未コミット差分（比較基点 `655550f`）

## 独立再確認結果

* **判定**：解消（`done`・2026-12-05 独立コンテキストワーカー実物照合）  
* **確認根拠**：`template/management/scripts/_lib/agents_sync.py` の `SyncPlan.cleanup_dirs`・`_plan_optional_skills()`・`plan_sync()`・`_cleanup_empty_subtrees()`・`apply_sync()`・`check_sync_drift()` を実物照合し、ファイル＋深いネスト空サブディレクトリ混在および空サブディレクトリ単体が 1 回の同期で完全削除され、`--dry-run` の非変更性・`--check` 出力および `deleted` の重複回避・シンボリックリンク安全性が確保されていること、および `tests/test_daily_scripts.py` の回帰テスト網羅を確認した。  
* **実行環境**：独立ワーカー静的実物照合（`view_file`）＋親セッション Linux / Python 3.14.4（全 46 テスト OK・`doctor.py` OK=9/WARN=0/ERROR=0）  
* **未確認事項**：サブエージェント環境でのシェル直接実行不可（動的検証は親セッション結果に依拠）、Windows 実機検証未実施
