---
id: 20261211-080653-ticket-context-policy-subagent-and-session-reset
title: スキル共通ポリシー（3層分担・委譲基準・案3-1）・セッションリセット導線・開始時確認の整備
status: open
created: 2026-12-11 08:06:53
updated: 2026-12-11 08:06:53
phase: drafting
phase_status: working
branch: feature/20261211-080653-ticket-context-policy-subagent-and-session-reset
parent: null
children: []
discussions: [20261208-135810-discussion-context-window-and-subagent-usage]
adrs: [20261211-080644-adr-context-optimization-and-subagent-policy]
---

# スキル共通ポリシー（3層分担・委譲基準・案3-1）・セッションリセット導線・開始時確認の整備

## 概要

コンテキスト逼迫を軽減するため、`template/AGENTS.md`・全スキル定義・ワーカー定義を 3 層役割分担へ再編する。  
あわせて、レビュー編集委譲（案 3-1）・`/clear` セッションリセット導線（統一案 1）・開始時確認の整理を実装する。

## AC（受け入れ条件）

* [ ] `template/AGENTS.md` に親セッションの委譲基準（途中経過の要否＋目安）が主語明記で定義されていること
* [ ] `template/AGENTS.md` にスリム委譲規約（必須 3 語：ゴール・対象範囲・変更可否＋再委譲禁止）と入力解決規約が定義されていること
* [ ] `template/AGENTS.md` にセッションリセット案内のルール本体と `aico-ticket-status` 起点の開始時確認が定義されていること
* [ ] 全スキル（コア 15・オプショナル 6）から 5 項目規約および 3 段階入力解決の重複コピペが除去されていること
* [ ] `worker-{high,middle,low}.md` に返却プロトコル（短文サマリ＋ファイル外出し）と共通停止条件が記載されていること
* [ ] `aico-review` および `aico-review-recheck` で、`review/` 配下への編集を許可しワーカー側で指摘作成・一覧更新まで完結させる手順へ更新されていること
* [ ] 該当 4 スキル（`plan`・`design`・`implement`・`review-fix`）の `## 報告形式` にセッションリセット参照トリガーが置かれ、`02.tutorial.md`・`04.user-guide.md` に `/clear` 活用例が追記されていること
* [ ] 関連仕様書（`docs/02.policy/`・`docs/03.spec/`）が更新され、`python3 -m unittest discover -s tests -v` が全件通過すること

## DoR（着手合意）

* **任せる範囲**：配布原本（`template/`・`docs/`・`tests/`）の仕様整合調査、計画策定、実装および検証
* **未決事項**：旧「5 項目規約」を参照している既存テスト・仕様書の洗い出し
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
* 関連チケット（並列・後続）：[20261211-080653-ticket-write-markdown-references-and-dir-optional-skills](../20261211-080653-ticket-write-markdown-references-and-dir-optional-skills/index.md) / [20261211-080653-ticket-compact-script-json-and-dedup-output](../20261211-080653-ticket-compact-script-json-and-dedup-output/index.md)
