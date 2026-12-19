---
id: 20261203-004941-discussion-improve-docs-tips
title: docs/01.tips のコピペ可能なガイドへの改善
status: done
created: 2026-12-03 00:49:41
updated: 2026-12-03 01:18:11
tickets:
  - 20261203-011811-ticket-improve-docs-tips
adrs: []
---

# docs/01.tips のコピペ可能なガイドへの改善

## 概要

`docs/01.tips/` を実践的なコピペ可能なガイドへ改善する方針を整理した。  
`ai-agent-tips.md` には実践のコツと厳選 Top5 のみを残し、`AGENTS.md` おすすめ設定の全体は別ファイルへ切り出したうえで、`write-markdown.md` を Vault の最新ルールへ更新する方針で合意した。

## 背景

現在の `docs/01.tips/` は実践上の小技や設定例をまとめた任意の参考資料として配置されているが、以下の課題がある。

* `AGENTS.md` に設定したい内容が通常の箇条書きや解説文に混在しており、そのままコピー＆ペーストして使いにくい。
* 「特におすすめ Top5」と配下のカテゴリ別セクションで記載が重複している一方、Top5 の一部項目が配下セクションに欠落している。
* 「作文系」セクションにおいて、考え方の説明と実際に `AGENTS.md` へ記述すべき設定内容が混在している。
* `write-markdown.md` が旧版のままであり、Vault 側で更新した最新の Markdown 文書作成ルールが反映されていない。

## 確認した事実と仮説

* **確認した事実**：
  * `docs/01.tips/` の現行ファイルは `ai-agent-tips.md` と `write-markdown.md` の 2 ファイルである。
  * `README.md` では `docs/01.tips/` を「3層の外（任意の参考資料）」と位置づけ、`docs/01.tips/ai-agent-tips.md` へリンクしている。
  * `docs/03.spec/08.adoption-and-migration.md` ではディレクトリ構成として `docs/01.tips/` のみを記載している。
  * `ai-agent-tips.md` 冒頭には「3分野」とあるが、実際の見出し構成は「コツ」と「AGENTS.mdおすすめ設定」の 2 分野であり齟齬がある。
  * `ai-agent-tips.md` の Top5 に含まれる「事前合意に含まれない作業…」および「パスワードやトークンなどの秘密情報…」は、配下のカテゴリ別セクションに記載がない。
  * Vault の `public/it/ai/policy/AI向けMarkdown文書作成ルール.md`（2026-12-03 01:07 更新）は、`name: markdown-authoring-guide` および英語の発火条件付き `description` を持ち、読みやすさの原則・形式の規約（ベース文体区分および表のセル内の `<br>`・中点箇条書きルールを含む）・表現の手本（NG → OK）の 3 部構成へ刷新されている。
  * `private/cheatsheets/おすすめのAGENTS.md.md` では「安全」セクション（commit/push・不可逆操作・秘密情報）が独立して整理されている。
* **仮説**：
  * 解説（読み物）とコピペ用コードブロックを明確に分離し、ユーザーレベル設定ファイルの配置先目安を添えることで、読者がそのまま自分の環境へ取り込みやすくなる。

## 議論・合意事項と理由

### 1. ファイル構成（3 ファイル構成）

以下の 3 ファイルで役割を分離する。

| ファイル | 役割 | 方針 |
| :--- | :--- | :--- |
| `docs/01.tips/ai-agent-tips.md` | 実践のコツと厳選 Top5 の入口ガイド | 「コツ」と「AGENTS.md おすすめ設定（特におすすめ Top5）」のみを残す。<br>Top5 はそのままコピペ可能なコードブロックとし、全体版およびスキル原本へリンクする。 |
| `docs/01.tips/recommended-agents-md.md`（仮称） | `AGENTS.md` おすすめ設定のコピペ用ガイド | 冒頭に使い方・配置先目安を置き、配下にそのまま貼れるフルセット（および必要に応じてカテゴリ別）のコードブロックを配置する。 |
| `docs/01.tips/write-markdown.md` | Markdown 作成スキルの原本 | ファイル名とスキル名（`write-markdown`）を維持したまま、内容を Vault 最新版へ更新する。 |

### 2. 「作文系」の考え方と実設定の分離

* **考え方の説明**（「AI の作文能力は重要であり、一言書くだけでは足りずスキル化が有効」という解説）は、`ai-agent-tips.md` の「コツ」セクション配下に新項目（例：`### 作文ルールはスキル化する`）として移す。
* **実際に `AGENTS.md` に貼る設定内容**（`write-markdown` スキルの使用指示）は、切り出し先ファイル（`recommended-agents-md.md`）の「ドキュメント・Markdown 作成」セクションに純粋なルール行として配置する。
* **理由**：解説と設定を分離することで、設定側のコピペ性を保ちつつ、「コツ」側で背景と狙いを一貫して読めるようにするため。

### 3. `write-markdown.md` の Vault 最新版取り込み

* ファイル名 `docs/01.tips/write-markdown.md` および frontmatter の `name: write-markdown` は維持する（既存リンクおよび参照との互換性を保つため）。
* Vault 固有の frontmatter（`created`・`updated`・`last_checked`・`tags`）は取り込み時に除外し、`name` と `description` のみを残す。
* `description` および本文は Vault `public/it/ai/policy/AI向けMarkdown文書作成ルール.md`（2026-12-03 01:07 更新版）の内容を取り込む。

### 4. `AGENTS.md` おすすめ設定の中身の方針

* 現行の `ai-agent-tips.md` の項目をベースとしつつ、汎用的な整理を行う。
* 「安全」セクション（秘密情報・commit/push 確認・元に戻せない操作の確認など）を新設し、Top5 にあって配下セクションから抜けていた項目の不整合を解消する。
* 「環境」セクションは引き続き汎用的な記載例として維持し、Vault `private/` 固有の個人環境設定や個人固有ルールは持ち込まない。
* ガイド地の文の文体統一（案内文書として敬体ベース、コピペ用コードブロック内は AI 向けの指示調・常体）および冒頭「3分野」の齟齬解消を行う。

## 未決事項

* 切り出す新ファイルの正式ファイル名（候補：`recommended-agents-md.md` / `agents-md-template.md` 等）の最終確定。
* `ai-agent-tips.md` の「コツ」内にある指示文例をコードブロック化するかどうかの細部設計（チケット計画時に確定）。
* `README.md` の参考資料リンクに新ファイルを追加するか、`ai-agent-tips.md` から辿る形に留めるかの判断（チケット計画時に確定）。

## 関連

* 起票チケット：[20261203-011811-ticket-improve-docs-tips](../04.tickets/archived/20261203-011811-ticket-improve-docs-tips/index.md)
* 対象ディレクトリ：[docs/01.tips/](../../docs/01.tips/)
* 既存ファイル：[docs/01.tips/ai-agent-tips.md](../../docs/01.tips/ai-agent-tips.md)
* 既存ファイル：[docs/01.tips/write-markdown.md](../../docs/01.tips/write-markdown.md)
