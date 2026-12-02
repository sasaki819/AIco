---
id: 20261203-011811-ticket-improve-docs-tips
title: docs/01.tips のコピペ可能なガイドへの改善
status: open
created: 2026-12-03 01:18:11
updated: 2026-12-03 01:18:11
phase: drafting
phase_status: working
branch: feature/20261203-011811-ticket-improve-docs-tips
parent: null
children: []
discussions: [20261203-004941-discussion-improve-docs-tips]
adrs: []
---

# docs/01.tips のコピペ可能なガイドへの改善

## 概要

`docs/01.tips/` を実践的でコピペ可能なガイドへ改善する。  
`ai-agent-tips.md` には実践のコツと厳選 Top5 のみを残して全体設定を別ファイルへ切り出し、作文系の考え方と設定内容を分離したうえで、`write-markdown.md` を Vault の最新ルールへ更新する。

## AC（受け入れ条件）

* [ ] `docs/01.tips/ai-agent-tips.md` の「AGENTS.mdおすすめ設定」には厳選 Top5（コピペ用コードブロック）のみを残し、切り出し先ファイルおよび `write-markdown.md` への導線を整えていること。
* [ ] 旧「作文系」の考え方の説明を `docs/01.tips/ai-agent-tips.md` の「コツ」セクション配下へ移し、実際に `AGENTS.md` へ記述する設定行を別ファイルへ分離していること。
* [ ] `AGENTS.md` おすすめ設定の全体を切り出した別ファイル（仮称：`docs/01.tips/recommended-agents-md.md`）を作成し、冒頭の使い方・配置先目安と、そのまま貼れるコピペ用コードブロックを備えていること。
* [ ] 切り出した設定ファイルに「安全」セクションを新設し、Top5 と配下セクションの抜け漏れ・不整合を解消し、「環境」セクションは汎用的な記載例として維持していること（個人固有設定は持ち込まないこと）。
* [ ] `docs/01.tips/write-markdown.md` のファイル名および frontmatter の `name: write-markdown` を維持しつつ、`description` および本文を Vault の `public/it/ai/policy/AI向けMarkdown文書作成ルール.md`（2026-12-03 01:07 更新版）へ更新していること（Vault 固有の frontmatter は除外すること）。
* [ ] 対象ファイルの文体・見出し構成・冒頭記述の齟齬（「3分野」等）およびリンク切れがないことを確認し、既存の自動テストおよび `doctor.py` が通過すること。

## DoR（着手合意）

* **任せる範囲**：`docs/01.tips/` 配下ファイルの構成刷新・文案作成・Vault 最新版取り込み、および必要に応じた `README.md` のリンク調整。
* **未決事項**：
  * 切り出す新ファイルの正式ファイル名（候補：`recommended-agents-md.md` / `agents-md-template.md` 等）
  * `ai-agent-tips.md` の「コツ」内にある指示文例をコードブロック化する範囲
  * `README.md` への新ファイルリンク追加要否
* **着手合意**：未合意

## 現在地

* **状況**：起票完了
* **ブロッカー（確認待ち）**：なし
* **次に取る行動**：DoR を確認し `aico-ticket-start` で作業ブランチを作成する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

変更されたプロジェクト資産はない。

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：
* **未検証項目と人の判断結果**：なし
* **プロジェクト側設計書・仕様書の更新確認**：未確認（不要時は理由を記載する）
* **ADR の要否判断**：未確認（不要時は理由、作成時は相対リンクを記載する）
* **関連記録への導線確認**：未確認

## 親子チケット・関連

* 関連議事録：[20261203-004941-discussion-improve-docs-tips](../../02.discussions/20261203-004941-discussion-improve-docs-tips.md)
* 対象ディレクトリ：[docs/01.tips/](../../../docs/01.tips/)
