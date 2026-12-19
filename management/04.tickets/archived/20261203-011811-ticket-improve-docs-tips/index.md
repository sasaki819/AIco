---
id: 20261203-011811-ticket-improve-docs-tips
title: docs/01.tips のコピペ可能なガイドへの改善
status: done
created: 2026-12-03 01:18:11
updated: 2026-12-03 02:03:09
phase: closing
phase_status: done
branch: feature/20261203-011811-ticket-improve-docs-tips
parent: null
children: []
discussions:
  - 20261203-004941-discussion-improve-docs-tips
adrs: []
---

# docs/01.tips のコピペ可能なガイドへの改善

## 概要

`docs/01.tips/` を実践的でコピペ可能なガイドへ改善する。  
`ai-agent-tips.md` には実践のコツと厳選 Top5 のみを残して全体設定を別ファイルへ切り出し、作文系の考え方と設定内容を分離したうえで、`write-markdown.md` を Vault の最新ルールへ更新する。

## AC（受け入れ条件）

* [x] `docs/01.tips/ai-agent-tips.md` の「AGENTS.mdおすすめ設定」には厳選 Top5（コピペ用コードブロック）のみを残し、切り出し先ファイルおよび `write-markdown.md` への導線を整えていること。
* [x] 旧「作文系」の考え方の説明を `docs/01.tips/ai-agent-tips.md` の「コツ」セクション配下へ移し、実際に `AGENTS.md` へ記述する設定行を別ファイルへ分離していること。
* [x] `AGENTS.md` おすすめ設定の全体を切り出した別ファイル（仮称：`docs/01.tips/recommended-agents-md.md`）を作成し、冒頭の使い方・配置先目安と、そのまま貼れるコピペ用コードブロックを備えていること。
* [x] 切り出した設定ファイルに「安全」セクションを新設し、Top5 と配下セクションの抜け漏れ・不整合を解消し、「環境」セクションは汎用的な記載例として維持していること（個人固有設定は持ち込まないこと）。
* [x] `docs/01.tips/write-markdown.md` のファイル名および frontmatter の `name: write-markdown` を維持しつつ、`description` および本文を Vault の `public/it/ai/policy/AI向けMarkdown文書作成ルール.md`（2026-12-03 01:07 更新版）へ更新していること（Vault 固有の frontmatter は除外すること）。
* [x] 対象ファイルの文体・見出し構成・冒頭記述の齟齬（「3分野」等）およびリンク切れがないことを確認し、既存の自動テストおよび `doctor.py` が通過すること。

## DoR（着手合意）

* **任せる範囲**：`docs/01.tips/` 配下ファイルの構成刷新・文案作成・Vault 最新版取り込み、および必要に応じた `README.md` のリンク調整。
* **未決事項**：
  * 切り出す新ファイルの正式ファイル名（候補：`recommended-agents-md.md` / `agents-md-template.md` 等）
  * `ai-agent-tips.md` の「コツ」内にある指示文例をコードブロック化する範囲
  * `README.md` への新ファイルリンク追加要否
* **着手合意**：合意済み（2026-12-03）

## 現在地

* **状況**：完了（人間 DoD 承認済み）
* **ブロッカー（確認待ち）**：なし
* **次に取る行動**：作業ブランチをコミットし、`main` へマージ後に一覧再生成・ブランチ削除・worktree 削除を行う

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/01.tips/ai-agent-tips.md` |
| `A` | `docs/01.tips/recommended-agents-md.md` |
| `M` | `docs/01.tips/write-markdown.md` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：AC 全 6 件達成。独立レビューおよび独立再確認（`worker-middle`、指摘 3 件すべて解消済み）、Vault `2026-12-03 01:07` 版との完全突合、自動テスト 38/38 OK、`doctor.py` 9/9 OK、対象 3 ファイルの品質検査（UTF-8/LF・ハード改行・構造・禁止語・リンク）異常 0 を確認した。
* **未検証項目と人の判断結果**：GitHub / IDE 上での実機レンダリング目視確認および 4 ツール公式最新仕様の外部 Web 確認は未実施。ローカルの構文・構造自動検査および既存検証記録での代替確認を受け入れて完了とする旨、人間承認済み（2026-12-03）。
* **プロジェクト側設計書・仕様書の更新確認**：不要（`docs/01.tips/` は `README.md` 定義の 3 層外の任意参考資料であり、`docs/03.spec/` 等の仕様変更はない）。
* **ADR の要否判断**：不要（複数作業やシステム構造に影響する設計判断ではなく、任意の参考ガイドの構成整理にとどまるため）。
* **関連記録への導線確認**：確認済み（議事録 [20261203-004941-discussion-improve-docs-tips](../../../02.discussions/20261203-004941-discussion-improve-docs-tips.md) と相互リンク済み）。

## 親子チケット・関連

* 関連議事録：[20261203-004941-discussion-improve-docs-tips](../../../02.discussions/20261203-004941-discussion-improve-docs-tips.md)
* 対象ディレクトリ：[docs/01.tips/](../../../../docs/01.tips)
