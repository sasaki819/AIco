---
id: 20261223-050409-ticket-ci-doctor-detached-head-fix
title: CI の detached HEAD 環境での doctor 誤検知を修正し CI 設定例を追加する
status: done
created: 2026-12-23 05:04:09
updated: 2026-12-24 21:54:48
phase: closing
phase_status: done
branch: feature/20261223-050409-ticket-ci-doctor-detached-head-fix
parent: null
children: []
discussions:
  - 20261223-034408-discussion-protected-branch-and-team-workflow
adrs:
  - 20261223-050356-adr-pr-only-workflow-and-dashboard-policy
---

# CI の detached HEAD 環境での doctor 誤検知を修正し CI 設定例を追加する

## 概要

GitHub Actions（`pull_request`）や GitLab CI（Merge Request パイプライン）などの detached HEAD 環境で `doctor.py` を実行すると、`check_index_freshness()` が統合ブランチ扱いとして全一覧を検査し、正しい PR / MR でも鮮度ドリフトの警告（`--strict` で失敗）が発生する問題を修正する。  
あわせて、GitHub Actions および GitLab CI で `doctor` を実行する最小設定例を仕様書・ユーザーガイドへ整備する。

## AC（受け入れ条件）

- [x] `template/management/scripts/doctor.py` および `_lib/indexes.py` に実行モード判別（明示オプション `--mode <auto|pr|integration>` 相当および CI 環境変数からの PR / MR コンテキスト自動判別）を実装し、detached HEAD の PR / MR 実行時に一覧鮮度ドリフトを誤検知しないこと。
- [x] 統合ブランチ上の通常実行および統合ブランチ向け明示モードでは、従来どおり一覧鮮度検査が動作し後方互換を維持すること。
- [x] PR / MR モードでは、フロントマター・リンク・レビュー・マーカー・改行コード等の整合性検査が正しく実行され、意図しない検査スキップが起きないこと。
- [x] `docs/03.spec/07.scripts.md`・`docs/04.user-guide/` および同期先の `template/management/01.manual/` へ CI 実行仕様と GitHub Actions / GitLab CI の最小設定例を追記すること。
- [x] detached HEAD・CI 環境変数・明示モード切替を検証する自動テストを追加し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・仕様書／ユーザーガイド（`docs/`）・自動テスト（`tests/`）の調査・計画・実装・クロスプラットフォーム検証（AIco 本体ルート直下の運営領域は次版リリース自己適用へ委ねる）。
- **未決事項**：オプション名・値（`--mode auto|pr|integration` 等）、GitHub Actions / GitLab CI 環境変数の判定優先順位、および CI 環境変数未設定のローカル detached HEAD（リベース中等）での既定挙動は `aico-ticket-plan` で確定する。
- **着手合意**：合意済み（2026-12-23）

## 現在地

- **状況**：完了確定済み（コミット・統合ブランチ反映待ち）
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：作業ブランチの変更をコミットし、`main` へ統合後（PR/MR またはローカルマージ）に `rebuild_indexes.py` を実行する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/04.user-guide/04.user-guide.md` |
| `M` | `template/management/01.manual/04.user-guide.md` |
| `M` | `template/management/scripts/_lib/git_utils.py` |
| `M` | `template/management/scripts/_lib/indexes.py` |
| `M` | `template/management/scripts/doctor.py` |
| `M` | `tests/helpers.py` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lib.py` |
| `M` | `tests/test_user_guide.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：
  - AC 1（達成）：`template/management/scripts/_lib/git_utils.py`（`is_inside_git_worktree()`）・`_lib/indexes.py`（`DoctorModeResolution`・`resolve_doctor_mode()`・`check_index_freshness()` モード対応）・`doctor.py`（`--mode {auto,pr,integration}`・`data.mode`・テキスト表示・`remediation` 3 分岐・`git_ok` 再利用）を実装し、`tests/test_lib.py`（優先 1〜4 全分岐）および `tests/test_daily_scripts.py`（`test_doctor_detached_head_ci_env_and_mode_switching`・`uv` 非依存検証含む）で確認済み。
  - AC 2（達成）：`test_doctor_non_git_directory_and_normal_branch_backward_compat` および `test_doctor_detached_head_ci_env_and_mode_switching` で統合ブランチ通常実行・GitLab 統合 `CI_COMMIT_BRANCH`・タグ push・`--mode integration` 明示での鮮度検査と `remediation` 後方互換を確認済み。
  - AC 3（達成）：`test_doctor_pr_mode_does_not_skip_other_categories` で Category 2（`branch_exists`）・Category 3（`GEMINI.md`・`tools/aico` CRLF・`.gitattributes` `eol=crlf` 属性不備）・Category 4（スキル同期ドリフト）・Category 5（マーカー破損）・Category 6（frontmatter 不正・CRLF・`cancelled` 指摘理由空欄）・Category 7（相対リンク切れ・Markdown 構造）がスキップされず検知されること、および `test_doctor_pr_mode_checks_matching_ticket_review_index_including_done` で対象チケット（`done` 未アーカイブ含む）の `review/index.md` 検査と対象外スキップを確認済み。
  - AC 4（達成）：`docs/03.spec/07.scripts.md`（第 5 章・6.2 節）・`docs/04.user-guide/04.user-guide.md`（第 6 章：`rules:` 付き GitLab CI 例・GitHub Actions 例・`branch_exists()` ref 取得条件・`--mode` 解説・`--strict` 前提）および同期先 `template/management/01.manual/04.user-guide.md` を更新し、`tests/test_user_guide.py` 11/11 OK（バイト完全一致）を確認済み。
  - AC 5（達成）：`tests/helpers.py`（`clear_ci_env`）・`tests/test_lib.py`・`tests/test_daily_scripts.py`・`tests/test_user_guide.py` を更新し、Linux（`python3 -m unittest discover -s tests -v` 102 件 OK・`tools/aico doctor --strict` 終了コード `0`）および Windows 11（`C:\Users\sasaki\data\aico`・`Python 3.15.2` / `uv 0.13.10`、管理者権限 102 件 OK・通常ユーザー権限 `gsudo -i Medium` 102 件 OK［skipped=24：シンボリックリンク権限不足の想定スキップ］・双方 `tools\aico.bat doctor --strict` 終了コード `0`、クリーン復帰済み）で検証済み。計画・設計・実装の全独立レビュー指摘 18 件を解消済み（未解決 0 件）。
- **未検証項目と人の判断結果**：GitHub Actions / GitLab CI 実環境上での実パイプライン実行（モック環境変数による単体・結合テストのみ実施済み）— 人間承認により受け入れ済み（2026-12-24）
- **プロジェクト側設計書・仕様書の更新確認**：更新済み（`docs/03.spec/07.scripts.md`・`docs/04.user-guide/04.user-guide.md`・同期先 `template/management/01.manual/04.user-guide.md`）
- **ADR の要否判断**：新規 ADR 不要（既存 ADR [20261223-050356-adr-pr-only-workflow-and-dashboard-policy](../../03.adr/20261223-050356-adr-pr-only-workflow-and-dashboard-policy.md) の決定事項 5 の枠内で完結）
- **関連記録への導線確認**：確認済み（議事録・ADR・後続チケットへの相対リンクおよび `doctor.py --strict` にてリンク切れ 0 件）

## 親子チケット・関連

- 議事録：[20261223-034408-discussion-protected-branch-and-team-workflow](../../02.discussions/20261223-034408-discussion-protected-branch-and-team-workflow.md)
- ADR：[20261223-050356-adr-pr-only-workflow-and-dashboard-policy](../../03.adr/20261223-050356-adr-pr-only-workflow-and-dashboard-policy.md)
- 後続チケット（PR 型運用モード）：[20261223-050409-ticket-pr-only-workflow-mode](../20261223-050409-ticket-pr-only-workflow-mode/index.md)
