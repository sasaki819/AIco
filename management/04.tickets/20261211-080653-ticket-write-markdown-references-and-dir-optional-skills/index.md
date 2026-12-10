---
id: 20261211-080653-ticket-write-markdown-references-and-dir-optional-skills
title: aico-write-markdown の references 分離とディレクトリ型オプショナルスキル対応
status: open
created: 2026-12-11 08:06:53
updated: 2026-12-11 08:06:53
phase: drafting
phase_status: working
branch: feature/20261211-080653-ticket-write-markdown-references-and-dir-optional-skills
parent: null
children: []
discussions: [20261208-135810-discussion-context-window-and-subagent-usage]
adrs: [20261211-080644-adr-context-optimization-and-subagent-policy]
---

# aico-write-markdown の references 分離とディレクトリ型オプショナルスキル対応

## 概要

反復読込される `aico-write-markdown`（現行 176 行 / 9,581B）を、コア規約の `SKILL.md` と詳細手本の `references/writing-guide.md` へ 2 層分離する。  
あわせて、`sync_agents.py`・`doctor.py`・インストーラをディレクトリ型オプショナルスキルへ対応させる。

## AC（受け入れ条件）

* [ ] `aico-write-markdown` が `template/management/templates/optional-skills/aico-write-markdown/` 配下の `SKILL.md` と `references/writing-guide.md` へ分離されていること
* [ ] `SKILL.md` がコア規約中心（目安 65〜75 行）へ圧縮され、定型記録では `references/` を読まず新規長文執筆・推敲時のみ参照する分岐条件が明記されていること
* [ ] `sync_agents.py`・`doctor.py`・`installer/` がディレクトリ型オプショナルスキルの再帰同期・無効化削除・診断・オーバーレイ注入に対応していること
* [ ] 単一 `.md` 形式のオプショナルスキルと共存でき、旧 `optional-skills/aico-write-markdown.md` からのアップグレード時に旧ファイル残存やエラーが起きないこと
* [ ] 関連仕様書・マニュアルが更新され、`python3 -m unittest discover -s tests -v` が全件通過すること

## DoR（着手合意）

* **任せる範囲**：ディレクトリ型オプショナルスキルの設計・実装、`aico-write-markdown` の分離、関連スクリプト・仕様書・テストの更新
* **未決事項**：チケット 3（`sync_agents.py` 同時変更）との実施順序調整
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

* 議事録：[20261208-135810-discussion-context-window-and-subagent-usage.md](../../02.discussions/20261208-135810-discussion-context-window-and-subagent-usage.md)
* ADR：[20261211-080644-adr-context-optimization-and-subagent-policy.md](../../03.adr/20261211-080644-adr-context-optimization-and-subagent-policy.md)
* 関連 ADR：[20261204-215304-adr-skill-customization-and-optional-skills.md](../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)
* 関連チケット（`sync_agents.py` 競合回避のため直列実施推奨）：[20261211-080653-ticket-compact-script-json-and-dedup-output](../20261211-080653-ticket-compact-script-json-and-dedup-output/index.md) / [20261211-080653-ticket-context-policy-subagent-and-session-reset](../20261211-080653-ticket-context-policy-subagent-and-session-reset/index.md)
