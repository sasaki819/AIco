---
id: 20261223-050409-ticket-dashboard-html-json-and-pages
title: Git 管理外 HTML ダッシュボード・AI 向け JSON 出力および Pages 公開例を追加する
status: open
created: 2026-12-23 05:04:09
updated: 2026-12-29 03:30:02
phase: drafting
phase_status: working
branch: feature/20261223-050409-ticket-dashboard-html-json-and-pages
parent: null
children: []
discussions:
  - 20261223-034408-discussion-protected-branch-and-team-workflow
adrs:
  - 20261223-050356-adr-pr-only-workflow-and-dashboard-policy
---

# Git 管理外 HTML ダッシュボード・AI 向け JSON 出力および Pages 公開例を追加する

## 概要

人向けの全体俯瞰（ローカル生成 HTML および任意の Pages 公開）と AI 向けの機械参照（JSON 出力）を同一の集計基盤から提供するダッシュボード生成機能を追加する。  
コマンド実行時に開いているブランチ上の管理記録原本から逆方向参照（Backlinks）を自動算出して表示し、3 者の情報源分離（AI＝JSON、チケット担当者＝ローカル HTML、管理者・他メンバー＝Pages HTML＋PR / MR 一覧）を完成させる。

## AC（受け入れ条件）

- [ ] Python 3.11+ 標準ライブラリのみで動作するダッシュボード生成スクリプト（`template/management/scripts/` 配下および `tools/aico` ランチャー対応）を追加し、読み取り専用の単一 HTML 生成（`--open` 対応）と同一データ構造の AI 向け JSON 出力（`--json`、逆参照 Backlinks 込み）を行えること。
- [ ] 既定の HTML 出力先を Git 非追跡ディレクトリ（例：`<management_root>/.generated/`＋自動 `.gitignore`）へ隔離し、誤って Git 追跡された場合は `doctor.py` で検知できること。
- [ ] 生成 HTML が XSS 対策（埋め込み JSON エスケープ・`innerHTML` 不使用）を満たし、チケット・議事録・ADR・Runbook の絞り込み・検索・詳細プレビュー・逆参照リンク移動、および生成日時と対象ブランチ名の明示を備えること（リモートブランチ走査および担当者表示は本チケットの対象外）。
- [ ] AI は生成 HTML を読まず `--json` を参照する規約を `template/AGENTS.md` および関連スキルへ反映すること。
- [ ] GitHub Pages / GitLab Pages での任意公開用 CI 設定例と、Private リポジトリにおける公開範囲の注意書き（閲覧制限不可時は CI Artifact またはローカル生成で代替する案内、および未マージ WIP は Git サーバーの PR / MR 一覧で確認する役割分担）を `docs/03.spec/`・`docs/04.user-guide/`・`template/management/01.manual/` へ整備すること。
- [ ] 自動テストを追加し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・仕様書／ユーザーガイド（`docs/`）・自動テスト（`tests/`）の調査・設計・実装・クロスプラットフォーム検証（AIco 本体ルート直下の運営領域は次版リリース自己適用へ委ねる）。
- **未決事項**：サブコマンド名・スクリプト名・出力パス詳細・HTML 内の原本リンク方式（ローカル相対／Web URL 切替）・データ不変時の書込スキップ有無と、`management/index.md` の冒頭の文（「統合済み記録の一覧であり」が、集計を止める `pr-only` の案内文と合わない）の直し方は、`aico-ticket-plan` で確定する。先行チケット（`20261223-050409-ticket-pr-only-workflow-mode`）の逆参照共通ライブラリ完了後に着手する。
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
- 先行チケット（PR 型運用モード）：[20261223-050409-ticket-pr-only-workflow-mode](../20261223-050409-ticket-pr-only-workflow-mode/index.md)
