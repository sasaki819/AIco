---
id: 20261223-050409-ticket-pr-only-workflow-mode
title: 保護ブランチ向けの PR 型運用モードを追加する
status: open
created: 2026-12-23 05:04:09
updated: 2026-12-23 05:04:09
phase: drafting
phase_status: working
branch: feature/20261223-050409-ticket-pr-only-workflow-mode
parent: null
children: []
discussions: [20261223-034408-discussion-protected-branch-and-team-workflow]
adrs: [20261223-050356-adr-pr-only-workflow-and-dashboard-policy]
---

# 保護ブランチ向けの PR 型運用モードを追加する

## 概要

統合ブランチが保護され、すべての変更に PR / MR の承認が必要なチーム向けに、「直接コミット型（既定）」と「PR 型」を切り替える運用モードを追加する。  
PR 型では作業ブランチ完結・一覧 5 ファイルの静的案内文固定・片方向参照（逆参照の動的算出）・`update` 対応・成果物と記録の一体管理（区切って閉じるガイド含む）を実現し、ゼロコンフリクト運用を成立させる。

## AC（受け入れ条件）

- [ ] `aico-manifest.json`（配布原本・`installer/`・`doctor.py` 検証を含む）へ単一の運用モード設定（既定：直接コミット型、新設：PR 型）を追加し、未指定時は現行の直接コミット型として後方互換を 100% 維持すること。
- [ ] PR 型において、変更系スクリプト（`create_*`・`archive_record.py`・`update.py` 等）が統合ブランチ上の直接実行を拒否して作業／管理用ブランチを要求し、起票〜完了を 1 PR で完結できること（起票のみの先行マージも動作すること）。
- [ ] PR 型において、`rebuild_indexes.py` および `doctor.py` が一覧 5 ファイルの `AICO:AUTO` 領域を静的案内文で固定扱いとし、PR 間で一覧差分を発生させないこと（手書き領域の保持と直接コミット型との可逆性を維持すること）。
- [ ] PR 型において、相互参照が派生側の記録のみへ片方向記録され既存記録（議事録・ADR・親チケット）へ書き戻さないこと、および逆方向参照（Backlinks）を走査算出する共通ライブラリを備えること。
- [ ] merge / squash / rebase のいずれのマージ方式でも状態・完了判定が破綻しないこと（Git 履歴ではなくチケット記録を基準に判定すること）。
- [ ] ポリシー・仕様書（`docs/02.policy/05.branching.md`・`docs/03.spec/` 該当章）・`template/AGENTS.md`・該当 `template/.agents/skills/aico-*`（`aico-ticket-plan` への PR サイズ確認観点追加を含む）・`docs/04.user-guide/`（作業ブランチは統合ブランチから切る・短命化・「区切って閉じる」手順・PR 型での `update` 手順を含む、および `template/management/01.manual/` 同期）を更新すること。
- [ ] 自動テストを拡充し、直接コミット型・PR 型の双方について Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー（`installer/`）・ポリシー／仕様書／ユーザーガイド（`docs/`）・自動テスト（`tests/`）の調査・設計・実装・クロスプラットフォーム検証（AIco 本体ルート直下の運営領域は次版リリース自己適用へ委ねる。影響範囲が大きいため、`aico-ticket-plan` 段階で分割が妥当と判断した場合は分割提案を行う）。
- **未決事項**：運用モードの設定キー名・値、PR 型における `aico-create-ticket` と `aico-ticket-start` の連携手順、PR 型での `tools/aico update` 実行手順、直接コミット型と PR 型の切替手順、および一覧 5 ファイルの固定案内文言は `aico-ticket-plan` で確定する。先行チケット（`20261223-050409-ticket-ci-doctor-detached-head-fix`）完了後に着手する。
- **着手合意**：未合意

## 現在地

- **状況**：起票完了
- **ブロッカー（確認待ち）**：なし（先行チケット完了後に着手予定）
- **次に取る行動**：先行チケット完了後に DoR を確認し `aico-ticket-start` で作業ブランチを作成する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

変更されたプロジェクト資産はない。

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：
- **未検証項目と人の判断結果**：なし
- **プロジェクト側設計書・仕様書の更新確認**：未確認（不要時は理由を記載する）
- **ADR の要否判断**：未確認（不要時は理由、作成時は相対リンクを記載する）
- **関連記録への導線確認**：未確認

## 親子チケット・関連

- 議事録：[20261223-034408-discussion-protected-branch-and-team-workflow](../../02.discussions/20261223-034408-discussion-protected-branch-and-team-workflow.md)
- ADR：[20261223-050356-adr-pr-only-workflow-and-dashboard-policy](../../03.adr/20261223-050356-adr-pr-only-workflow-and-dashboard-policy.md)
- 先行チケット（CI 誤検知修正）：[20261223-050409-ticket-ci-doctor-detached-head-fix](../20261223-050409-ticket-ci-doctor-detached-head-fix/index.md)
- 後続チケット（HTML / JSON ダッシュボード）：[20261223-050409-ticket-dashboard-html-json-and-pages](../20261223-050409-ticket-dashboard-html-json-and-pages/index.md)
