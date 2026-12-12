---
name: aico-ticket-pr
description: 作業ブランチの差分とチケット記録から Pull Request / Merge Request 用の Title と Description（Markdown）を出力する。
---

# aico-ticket-pr

## 目的

作業ブランチの変更内容とチケット記録から、GitHub PR / GitLab MR の作成画面へそのまま貼り付けられる Title と Description（Markdown）を生成して出力する。リモートへの push や PR/MR の自動作成自体は行わない。  
本スキルは**完全オプショナル**であり、ローカルマージ運用や複数の PR/MR テンプレートを使い分けるプロジェクトでは利用しなくても AIco の全ワークフローを完結できる。

## 入力

* 対象チケット ID（省略可）
* 比較先ブランチ（省略時は `aico-manifest.json` の `integration_branch`）
* 使用するテンプレートファイルパス（任意）

## 前提条件

* 比較先ブランチとの差分（または未マージコミット）が存在すること。

## 手順

1. 対象チケットが特定できた場合は、`index.md`（概要・AC・DoD・変更ファイル・関連議事録／ADR）および `plan.md`（合意仕様・検証方針・判断ログ）を読み込む（チケットに紐づかない作業ブランチの場合は差分とコミット履歴のみで進める）。
2. 比較先ブランチとの `git diff --name-status`・主要差分および `git log` を実物照合し、記録内容と実装差分に食い違いがないか確認する（差分要約・文面生成は推奨ワーカー `worker-middle` または `worker-low` へ委譲可）。
3. 以下の優先順で Description のテンプレートを決定する。
   1. ユーザーが明示指定したテンプレートファイル
   2. `aico-manifest.json` の `pr_template`（非空かつ実ファイルが存在する場合）
   3. AIco 標準構成（概要 / 主な変更内容 / 検証結果・未確認事項 / 関連チケット・ADR・議事録 / レビュー観点）
4. プロジェクト固有の Markdown 規約・スキル（未定義かつ有効時のみ `aico-write-markdown` を適用、二重適用しない）に従い、実物差分・検証結果と整合した Title と Description を生成する。テンプレート内に確認チェックリストがある場合でも、実物確認・検証が完了していない項目には勝手にチェック（`[x]`）を入れず `[ ]` のまま残し、未確認事項として明記する。

## 完了条件と状態更新

* 実物差分と整合した PR/MR 用 Title と Description が出力されていること。
* 状態変更・push・PR/MR 作成操作は行わない。

## 報告形式

* PR/MR 作成画面へそのまま転記できる Title および Description（Markdown ブロック）
