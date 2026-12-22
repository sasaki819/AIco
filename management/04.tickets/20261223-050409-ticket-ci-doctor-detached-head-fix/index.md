---
id: 20261223-050409-ticket-ci-doctor-detached-head-fix
title: CI の detached HEAD 環境での doctor 誤検知を修正し CI 設定例を追加する
status: open
created: 2026-12-23 05:04:09
updated: 2026-12-23 05:04:09
phase: drafting
phase_status: working
branch: feature/20261223-050409-ticket-ci-doctor-detached-head-fix
parent: null
children: []
discussions: [20261223-034408-discussion-protected-branch-and-team-workflow]
adrs: [20261223-050356-adr-pr-only-workflow-and-dashboard-policy]
---

# CI の detached HEAD 環境での doctor 誤検知を修正し CI 設定例を追加する

## 概要

GitHub Actions（`pull_request`）や GitLab CI（Merge Request パイプライン）などの detached HEAD 環境で `doctor.py` を実行すると、`check_index_freshness()` が統合ブランチ扱いとして全一覧を検査し、正しい PR / MR でも鮮度ドリフトの警告（`--strict` で失敗）が発生する問題を修正する。  
あわせて、GitHub Actions および GitLab CI で `doctor` を実行する最小設定例を仕様書・ユーザーガイドへ整備する。

## AC（受け入れ条件）

- [ ] `template/management/scripts/doctor.py` および `_lib/indexes.py` に実行モード判別（明示オプション `--mode <auto|pr|integration>` 相当および CI 環境変数からの PR / MR コンテキスト自動判別）を実装し、detached HEAD の PR / MR 実行時に一覧鮮度ドリフトを誤検知しないこと。
- [ ] 統合ブランチ上の通常実行および統合ブランチ向け明示モードでは、従来どおり一覧鮮度検査が動作し後方互換を維持すること。
- [ ] PR / MR モードでは、フロントマター・リンク・レビュー・マーカー・改行コード等の整合性検査が正しく実行され、意図しない検査スキップが起きないこと。
- [ ] `docs/03.spec/07.scripts.md`・`docs/04.user-guide/` および同期先の `template/management/01.manual/` へ CI 実行仕様と GitHub Actions / GitLab CI の最小設定例を追記すること。
- [ ] detached HEAD・CI 環境変数・明示モード切替を検証する自動テストを追加し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・仕様書／ユーザーガイド（`docs/`）・自動テスト（`tests/`）の調査・計画・実装・クロスプラットフォーム検証（AIco 本体ルート直下の運営領域は次版リリース自己適用へ委ねる）。
- **未決事項**：オプション名・値（`--mode auto|pr|integration` 等）、GitHub Actions / GitLab CI 環境変数の判定優先順位、および CI 環境変数未設定のローカル detached HEAD（リベース中等）での既定挙動は `aico-ticket-plan` で確定する。
- **着手合意**：未合意

## 現在地

- **状況**：起票完了
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：DoR を確認し `aico-ticket-start` で作業ブランチを作成する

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
- 後続チケット（PR 型運用モード）：[20261223-050409-ticket-pr-only-workflow-mode](../20261223-050409-ticket-pr-only-workflow-mode/index.md)
