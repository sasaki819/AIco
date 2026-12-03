---
id: 20261204-020109-ticket-antigravity-subagent-compat
title: Antigravity（正規 CLI・ACP ハーネス）のサブエージェント互換性改善と運用方針反映
status: open
created: 2026-12-04 02:01:09
updated: 2026-12-04 02:01:09
phase: drafting
phase_status: working
branch: feature/20261204-020109-ticket-antigravity-subagent-compat
parent: null
children: []
discussions: [20261204-015540-discussion-antigravity-subagent-compat]
adrs: []
---

# Antigravity（正規 CLI・ACP ハーネス）のサブエージェント互換性改善と運用方針反映

## 概要

議事録 [20261204-015540-discussion-antigravity-subagent-compat](../../02.discussions/20261204-015540-discussion-antigravity-subagent-compat.md) の合意に基づき、正規 Antigravity（`agy` 1.5.20 / Desktop）での `.agents/agents/worker-{high,middle,low}.md` サブエージェント互換性を検証・改善し、あわせて外部 ACP / ローカルハーネス環境におけるフォールバック原則を仕様・ユーザーガイドへ反映する。

## AC（受け入れ条件）

* [ ] 正規 `agy`（1.5.20）を用いた最小実機検証により、`subagent: true`・`mainAgent: false`・`tools` 省略時および指定時の `invoke_subagent` 挙動と互換ツール名を確認・確定していること。
* [ ] 検証・合意に基づき [agents_sync.py](../../../template/management/scripts/_lib/agents_sync.py) の Antigravity ワーカー生成仕様（`subagent` / `mainAgent` / `tools` 等）および関連テスト（`tests/`）を更新し、`python3 -m unittest discover -s tests -v` と `tools/aico.sh doctor` が通過すること。
* [ ] [05. エージェント設定・同期・ワーカー仕様](../../../docs/03.spec/05.agent-config.md)（および必要に応じた関連方針・仕様・スキル案内）へ、Antigravity フロントマター出力仕様および外部 ACP / ローカルハーネス環境でのフォールバック原則（独立コンテキスト代替と制約明記）を反映していること。
* [ ] [05. おすすめ worker_models 設定例](../../../docs/04.user-guide/05.worker-models.md) および配布マニュアル [05.worker-models.md](../../../template/management/01.manual/05.worker-models.md) へ外部 ACP ハーネス制約の補足注記を反映し、両ファイルがバイト単位で一致していること。
* [ ] ルート直下の運営領域（`AGENTS.md`・`.agents/`・`management/01.manual/` 等）を手作業で改変せず、配布原資側（`template/`・`docs/`・`tests/`）のみを更新対象としていること。

## DoR（着手合意）

* **任せる範囲**：正規 `agy` CLI での最小実機検証、仕様書・配布実装・配布マニュアル・ユーザーガイド・自動テストの更新およびテスト検証まで。
* **未決事項**：
  * 実機検証で確定する `tools` 出力の有無および互換ツール名リスト（`read_file` 系 vs `view_file` 系）。
  * フォールバック原則を仕様書・ガイドに加えて各スキル本文（`aico-review` 等）へどこまで反映するか（`aico-ticket-plan` で調査・合意する）。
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

* 元議事録：[20261204-015540-discussion-antigravity-subagent-compat](../../02.discussions/20261204-015540-discussion-antigravity-subagent-compat.md)
* 関連仕様：[05. エージェント設定・同期・ワーカー仕様](../../../docs/03.spec/05.agent-config.md)
* 関連方針：[06. エージェント・スキル方針](../../../docs/02.policy/06.agent-and-skills.md)
* 関連ガイド：[05. おすすめ worker_models 設定例](../../../docs/04.user-guide/05.worker-models.md)
* 関連実装：[agents_sync.py](../../../template/management/scripts/_lib/agents_sync.py)
