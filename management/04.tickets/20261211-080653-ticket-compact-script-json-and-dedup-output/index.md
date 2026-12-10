---
id: 20261211-080653-ticket-compact-script-json-and-dedup-output
title: スクリプト --json 出力のコンパクト化と二重・全件出力のスリム化
status: open
created: 2026-12-11 08:06:53
updated: 2026-12-11 08:06:53
phase: drafting
phase_status: working
branch: feature/20261211-080653-ticket-compact-script-json-and-dedup-output
parent: null
children: []
discussions: [20261208-135810-discussion-context-window-and-subagent-usage]
adrs: [20261211-080644-adr-context-optimization-and-subagent-policy]
---

# スクリプト --json 出力のコンパクト化と二重・全件出力のスリム化

## 概要

管理スクリプトの `--json` 出力によるツール実行履歴の圧迫を解消する。  
`_lib/cli.py` の 1 行コンパクト JSON 化と、主要スクリプトの二重出力・全件展開のスリム化を実施する。

## AC（受け入れ条件）

* [ ] `_lib/cli.py` の `--json` 出力が既定で 1 行コンパクト JSON となり、人間向けの整形出力オプション（`--pretty` 等）が追加されていること
* [ ] `doctor.py --json` の二重出力（`checks` と `warnings`/`errors`）および初期 `worker_models` 未設定の大量 `WARN` が整理・集約されていること
* [ ] `sync_agents.py`・`update_changed_files.py`・`update_frontmatter.py` の重複フィールドや不要な全件展開が簡素化されていること
* [ ] 関連仕様書（`docs/03.spec/07.scripts.md` 等）が更新され、`python3 -m unittest discover -s tests -v` が全件通過すること

## DoR（着手合意）

* **任せる範囲**：対象スクリプトの JSON スキーマとテスト依存の調査、スリム化仕様の設計・実装・検証
* **未決事項**：各スクリプトの省略項目とオプション設計（`plan` で合意）、チケット 2 との直列実施順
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
* 関連チケット（`sync_agents.py` 競合回避のため直列実施推奨）：[20261211-080653-ticket-write-markdown-references-and-dir-optional-skills](../20261211-080653-ticket-write-markdown-references-and-dir-optional-skills/index.md) / [20261211-080653-ticket-context-policy-subagent-and-session-reset](../20261211-080653-ticket-context-policy-subagent-and-session-reset/index.md)
