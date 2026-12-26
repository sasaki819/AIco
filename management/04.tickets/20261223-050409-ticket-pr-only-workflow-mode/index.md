---
id: 20261223-050409-ticket-pr-only-workflow-mode
title: 保護ブランチ向けの PR 型運用モードを追加する
status: done
created: 2026-12-23 05:04:09
updated: 2026-12-27 00:52:34
phase: closing
phase_status: done
branch: feature/20261223-050409-ticket-pr-only-workflow-mode
parent: null
children: []
discussions:
  - 20261223-034408-discussion-protected-branch-and-team-workflow
adrs:
  - 20261223-050356-adr-pr-only-workflow-and-dashboard-policy
---

# 保護ブランチ向けの PR 型運用モードを追加する

## 概要

統合ブランチが保護され、すべての変更に PR / MR の承認が必要なチーム向けに、「直接コミット型（既定）」と「PR 型」を切り替える運用モードを追加する。  
PR 型では作業ブランチ完結・一覧 5 ファイルの静的案内文固定・片方向参照（逆参照の動的算出）・`update` 対応・成果物と記録の一体管理（区切って閉じるガイド含む）を実現し、ゼロコンフリクト運用を成立させる。  
なお、変更範囲が大きいため本チケットは 2 チケット分割の Part 1（コア実装・基盤仕様・テスト）とし、`AGENTS.md`・スキル・ワークフロー仕様・ユーザーガイド更新は Part 2 後続チケットとして切り出す。

## AC（受け入れ条件）

- [x] `aico-manifest.json`（配布原本・`installer/`・`doctor.py` 検証を含む）へ単一の運用モード設定（既定：直接コミット型、新設：PR 型）を追加し、未指定時は現行の直接コミット型として後方互換を 100% 維持すること。
- [x] PR 型において、変更系スクリプト（`create_*`・`archive_record.py`・`update.py` 等）が統合ブランチ上の直接実行を拒否して作業／管理用ブランチを要求し、起票〜完了を 1 PR で完結できること（起票のみの先行マージも動作すること）。
- [x] PR 型において、`rebuild_indexes.py` および `doctor.py` が一覧 5 ファイルの `AICO:AUTO` 領域を静的案内文で固定扱いとし、PR 間で一覧差分を発生させないこと（手書き領域の保持と、`pr-only` → `local-update` 切替時の双方向参照一括補完を含め直接コミット型との可逆性を維持すること）。
- [x] PR 型において、相互参照が派生側の記録のみへ片方向記録され既存記録（議事録・ADR・親チケット）へ書き戻さないこと、および逆方向参照（Backlinks）を走査算出する共通ライブラリを備えること。
- [x] merge / squash / rebase のいずれのマージ方式でも状態・完了判定が破綻しないこと（Git 履歴ではなくチケット記録を基準に判定すること）。
- [x] ポリシー・基盤仕様書（`docs/02.policy/05.branching.md`・`docs/03.spec/01.directory-and-naming.md`・`02.records-and-templates.md`・`04.branching.md`・`07.scripts.md`・`08.adoption-and-migration.md`）を更新し、Part 2 後続チケット（スキル・`AGENTS.md`・ワークフロー仕様・ユーザーガイド更新）の切り出し仕様・起票内容を `plan.md` へ確定すること（Part 2 のチケット起票自体は統合ブランチ `main` 反映時に実施する）。
- [x] 自動テストを拡充し、直接コミット型・PR 型の双方について Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー（`installer/`）・ポリシー／仕様書／ユーザーガイド（`docs/`）・自動テスト（`tests/`）の調査・設計・実装・クロスプラットフォーム検証（AIco 本体ルート直下の運営領域は次版リリース自己適用へ委ねる。影響範囲が大きいため、`aico-ticket-plan` 段階で分割が妥当と判断した場合は分割提案を行う）。
- **未決事項**：運用モードの設定キー名・値、PR 型における `aico-create-ticket` と `aico-ticket-start` の連携手順、PR 型での `tools/aico update` 実行手順、直接コミット型と PR 型の切替手順、および一覧 5 ファイルの固定案内文言は `aico-ticket-plan` で確定する。先行チケット（`20261223-050409-ticket-ci-doctor-detached-head-fix`）完了後に着手する（2026-12-25 計画策定にて `integration_policy: local-update / pr-only`・双方向補完・2 チケット分割で合意済み）。
- **着手合意**：合意済み（2026-12-24）

## 現在地

- **状況**：Part 1 を完了確定した（2026-12-27 人間承認）
  - 自動テスト 157 件（うち新規 55 件）は Linux・Windows 11（管理者／通常権限）のすべてで失敗 0 件、`doctor --strict` も全環境で通過した。
  - Windows 11 通常権限のみ、シンボリックリンク作成権限の不足で既存テストに skip が 24 件ある（管理者権限では skip 0 件）。
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：なし（残りの作業は、下記「親子チケット・関連」の後続チケット 2 件で行う）

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/02.policy/05.branching.md` |
| `M` | `docs/03.spec/01.directory-and-naming.md` |
| `M` | `docs/03.spec/02.records-and-templates.md` |
| `M` | `docs/03.spec/04.branching.md` |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/03.spec/08.adoption-and-migration.md` |
| `M` | `installer/install.py` |
| `M` | `installer/upgrade.py` |
| `M` | `template/management/aico-manifest.json` |
| `M` | `template/management/scripts/_lib/cli.py` |
| `M` | `template/management/scripts/_lib/indexes.py` |
| `M` | `template/management/scripts/_lib/manifest.py` |
| `A` | `template/management/scripts/_lib/references.py` |
| `M` | `template/management/scripts/_lib/validation.py` |
| `M` | `template/management/scripts/create_review_finding.py` |
| `M` | `template/management/scripts/create_ticket.py` |
| `M` | `template/management/scripts/create_ticket_note.py` |
| `M` | `template/management/scripts/doctor.py` |
| `M` | `template/management/scripts/init.py` |
| `M` | `template/management/scripts/rebuild_indexes.py` |
| `M` | `template/management/scripts/record_review_run.py` |
| `M` | `template/management/scripts/sync_agents.py` |
| `M` | `template/management/scripts/ticket_status.py` |
| `M` | `template/management/scripts/update_changed_files.py` |
| `M` | `template/management/scripts/update_frontmatter.py` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lib.py` |
| `M` | `tests/test_lifecycle.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：
  - AC 1（達成）：`integration_policy`（`"local-update"`［既定］／`"pr-only"`）を配布原本の `aico-manifest.json`・`_lib/manifest.py`・`installer/install.py`・`installer/upgrade.py` へ実装し、`doctor.py` でも検証する。未記載時は `local-update` として扱う。  
    変更前からある自動テスト 102 件は、テスト本体を変えずに全件通過した。変更前後の出力比較でも、差は仕様で定めた追加項目と文言だけだった（実装レビュー round1）。
  - AC 2（達成）：`test_pr_only_branch_guard_on_all_mutating_scripts`・`test_init_switch_to_pr_only_needs_working_branch`・`test_update_pr_only_project_keeps_settings_and_guards_branches` で、全変更系スクリプトが統合ブランチと detached HEAD での実行を拒否することを確認した。  
    1 PR での起票〜完了と、起票のみの先行マージは `test_pr_only_single_pr_and_ticket_first_flows` で確認した。
  - AC 3（達成）：`test_static_notices_match_spec`・`test_pr_only_shared_indexes_stay_static`・`test_check_index_freshness_under_pr_only` で、一覧 5 ファイルの案内文固定・差分なし・手書き領域の保持を確認した。  
    `local-update` への復帰は `test_init_switch_back_completes_refs_on_any_branch`、途中で失敗した後の再実行は `test_init_interrupted_switch_back_resumes_on_rerun` で確認した。
  - AC 4（達成）：`test_references_are_one_directional_only_under_pr_only` で、既存記録へ書き戻さないことを確認した。  
    逆参照は新規の共通ライブラリ `_lib/references.py`（`build_relations_index()` 等）で算出し、`TestReferences` で確認した。
  - AC 5（達成）：`test_pr_only_completed_ticket_across_merge_methods` で、merge・squash・rebase の 3 方式とも完了判定と `doctor.py --strict` が破綻しないことを確認した。
  - AC 6（達成）：対象の 6 文書を更新し、Part 2 の切り出し仕様と起票内容を `plan.md` §1 に確定した。完了確認で、下記「仕様書の更新確認」のポリシー 3 文書を Part 2 の対象へ加えた。
  - AC 7（達成）：自動テストを 102 件から 157 件へ拡充した。Linux（Python 3.14.4）と Windows 11（Python 3.15.2、管理者権限・通常権限）のすべてで失敗 0 件、`doctor --strict` は終了コード `0` だった。  
    Windows 11 通常権限のみ、シンボリックリンク作成権限の不足で既存テストに skip が 24 件ある（管理者権限では skip 0 件）。Windows 側の作業ツリーはクリーンへ戻した。
  - 独立レビュー：計画 12 件・設計 9 件・実装 3 件の指摘をすべて解消した（未解決 0 件）。
- **未検証項目と人の判断結果**：次の 4 項目は、未検証のまま受け入れて完了とした（2026-12-27 人間承認）。
  - GitHub Actions / GitLab CI の実パイプライン（環境変数の模擬のみ実施）
  - 保護ブランチを設定した実サーバーでの PR / MR 運用（模擬リポジトリのみ実施）
  - macOS での動作
  - 処理中にプロセスが強制終了された場合の復旧（例外による中断のみ確認）
- **プロジェクト側設計書・仕様書の更新確認**：更新済み（`docs/02.policy/05.branching.md`、`docs/03.spec/` の `01`・`02`・`04`・`07`・`08` 章）。  
  次のポリシー 3 文書には `pr-only` を考慮していない記述が残っており、Part 2 で直す（2026-12-27 人間承認）。
  - `docs/02.policy/01.core-concepts.md` 5 章：ブランチの責務と「作業ブランチから共有ファイルを更新してはならない」が `local-update` だけを前提としている。
  - `docs/02.policy/03.information-management.md` 5 章：一覧とダッシュボードの自動集計だけを前提としている。
  - `docs/02.policy/02.glossary-and-overview.md` 5.1 節：「統合ポリシー」と「管理用ブランチ」が用語表にない。
- **ADR の要否判断**：新規 ADR は不要である。既存 ADR [20261223-050356-adr-pr-only-workflow-and-dashboard-policy](../../03.adr/20261223-050356-adr-pr-only-workflow-and-dashboard-policy.md) の決定事項 1・2・5 の枠内で実装した。ADR が計画へ委ねた設定キー名と値は、`plan.md` の判断ログと `docs/03.spec/01.directory-and-naming.md` に記録した。
- **関連記録への導線確認**：確認済み（議事録・ADR・先行／後続チケットへの相対リンクがあり、`doctor --strict` でリンク切れ 0 件）。別チケット候補 6 件は `plan.md` §1 に記録した。

## 親子チケット・関連

- 議事録：[20261223-034408-discussion-protected-branch-and-team-workflow](../../02.discussions/20261223-034408-discussion-protected-branch-and-team-workflow.md)
- ADR：[20261223-050356-adr-pr-only-workflow-and-dashboard-policy](../../03.adr/20261223-050356-adr-pr-only-workflow-and-dashboard-policy.md)
- 先行チケット（CI 誤検知修正）：[20261223-050409-ticket-ci-doctor-detached-head-fix](../20261223-050409-ticket-ci-doctor-detached-head-fix/index.md)
- 後続チケット（HTML / JSON ダッシュボード）：[20261223-050409-ticket-dashboard-html-json-and-pages](../20261223-050409-ticket-dashboard-html-json-and-pages/index.md)
- 後続チケット（Part 2：スキル・`AGENTS.md`・関連文書の対応）：[20261227-010511-ticket-pr-only-skills-and-docs](../20261227-010511-ticket-pr-only-skills-and-docs/index.md)
- 後続チケット（既存不具合 7 件の修正）：[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md)
