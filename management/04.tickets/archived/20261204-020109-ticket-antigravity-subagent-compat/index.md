---
id: 20261204-020109-ticket-antigravity-subagent-compat
title: Antigravity（正規 CLI・ACP ハーネス）のサブエージェント互換性改善と運用方針反映
status: done
created: 2026-12-04 02:01:09
updated: 2026-12-04 11:37:05
phase: closing
phase_status: done
branch: feature/20261204-020109-ticket-antigravity-subagent-compat
parent: null
children: []
discussions:
  - 20261204-015540-discussion-antigravity-subagent-compat
adrs: []
---

# Antigravity（正規 CLI・ACP ハーネス）のサブエージェント互換性改善と運用方針反映

## 概要

議事録 [20261204-015540-discussion-antigravity-subagent-compat](../../../02.discussions/20261204-015540-discussion-antigravity-subagent-compat.md) の合意に基づき、正規 Antigravity（`agy` 1.5.20 / Desktop）での `.agents/agents/worker-{high,middle,low}.md` サブエージェント互換性を検証・改善し、あわせて外部 ACP / ローカルハーネス環境におけるフォールバック原則を仕様・ユーザーガイドへ反映する。

## AC（受け入れ条件）

* [x] 正規 `agy`（1.5.20）を用いた最小実機検証により、`subagent: true`・`mainAgent: false`・`tools` 省略時および指定時の `invoke_subagent` 挙動と互換ツール名を確認・確定していること。
* [x] 検証・合意に基づき [agents_sync.py](../../../../template/management/scripts/_lib/agents_sync.py) の Antigravity ワーカー生成仕様（`subagent` / `mainAgent` / `tools` 等）および関連テスト（`tests/`）を更新し、`python3 -m unittest discover -s tests -v` と `tools/aico.sh doctor` が通過すること。
* [x] [05. エージェント設定・同期・ワーカー仕様](../../../../docs/03.spec/05.agent-config.md)（および必要に応じた関連方針・仕様・スキル案内）へ、Antigravity フロントマター出力仕様および外部 ACP / ローカルハーネス環境でのフォールバック原則（独立コンテキスト代替と制約明記）を反映していること。
* [x] [05. おすすめ worker_models 設定例](../../../../docs/04.user-guide/05.worker-models.md) および配布マニュアル [05.worker-models.md](../../../../template/management/01.manual/05.worker-models.md) へ外部 ACP ハーネス制約の補足注記を反映し、両ファイルがバイト単位で一致していること。
* [x] ルート直下の運営領域（`AGENTS.md`・`.agents/`・`management/01.manual/` 等）を手作業で改変せず、配布原資側（`template/`・`docs/`・`tests/`）のみを更新対象としていること。

## DoR（着手合意）

* **任せる範囲**：正規 `agy` CLI での最小実機検証、仕様書・配布実装・配布マニュアル・ユーザーガイド・自動テストの更新およびテスト検証まで。
* **未決事項**：
  * 実機検証で確定する `tools` 出力の有無および互換ツール名リスト（`read_file` 系 vs `view_file` 系）。→ [plan.md](plan.md) にて確定済み。
  * フォールバック原則を仕様書・ガイドに加えて各スキル本文（`aico-review` 等）へどこまで反映するか（`aico-ticket-plan` で調査・合意する）。→ [plan.md](plan.md) にて合意済み。
* **着手合意**：合意済み（2026-12-04）

## 現在地

* **状況**：`closing / done`（全 AC `[x]`・DoD・人間承認確定、チケット完了）
* **ブロッカー（確認待ち）**：なし
* **次に取る行動**：作業ブランチでの1回コミットおよび統合ブランチ（`main`）への反映（PR/MR またはローカルマージ）・統合側一覧再生成（`rebuild_indexes.py`）へ進む

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/02.policy/06.agent-and-skills.md` |
| `M` | `docs/03.spec/05.agent-config.md` |
| `M` | `docs/03.spec/06.skills.md` |
| `M` | `docs/04.user-guide/05.worker-models.md` |
| `M` | `template/.agents/skills/aico-review-recheck/SKILL.md` |
| `M` | `template/.agents/skills/aico-review/SKILL.md` |
| `M` | `template/management/01.manual/05.worker-models.md` |
| `M` | `template/management/scripts/_lib/agents_sync.py` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lib.py` |
| `M` | `tests/test_lifecycle.py` |
| `M` | `tests/test_user_guide.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：
  * AC1（正規 `agy` 実機検証）：`agy` 1.5.20（一時ディレクトリ導入環境）にて `subagent: true`・`mainAgent: false`・`tools`（省略時 vs CLI 互換 6 ツール）の `agy agents` / `Available subagents` / `invoke_subagent` 挙動を確定済み（[実機検証記録](notes/001-agy-subagent-verification.md)）。
  * AC2（配布実装・テスト）：[agents_sync.py](../../../../template/management/scripts/_lib/agents_sync.py) および `tests/` 4 ファイル更新後、`python3 -m unittest discover -s tests -v`（40/40 OK）および `tools/aico.sh doctor --strict --json`（`OK=9, WARN=0, ERROR=0`）を通過。
  * AC3（方針・仕様・スキル）：[06.agent-and-skills.md](../../../../docs/02.policy/06.agent-and-skills.md)・[05.agent-config.md](../../../../docs/03.spec/05.agent-config.md)・[06.skills.md](../../../../docs/03.spec/06.skills.md) および配布版 [aico-review](../../../../template/.agents/skills/aico-review/SKILL.md)・[aico-review-recheck](../../../../template/.agents/skills/aico-review-recheck/SKILL.md) へ反映済み（`implementation` Round 1 指摘 2 件も修正・再確認 `done`）。
  * AC4（ガイド・マニュアル同期）：[05.worker-models.md](../../../../docs/04.user-guide/05.worker-models.md) と [配布版 05.worker-models.md](../../../../template/management/01.manual/05.worker-models.md) のバイト一致を `cmp -s` および `test_user_guide.py` で確認済み。
  * AC5（運営領域非改変）：`git status --short` および `## 変更ファイル`（12 件：`docs/` 4・`template/` 4・`tests/` 4）のとおり、ルート直下運営領域（`AGENTS.md`・`.agents/`・`management/01.manual/`）への手動改変なし。
* **未検証項目と人の判断結果**：Antigravity Desktop GUI 上での表示・呼び出し挙動（ヘッドレス Linux / CLI 実行環境のため未検証。同一仕様の正規 `agy` CLI 1.5.20 では検証済み）。→ 人間判断（2026-12-04）：受け入れて完了確定とする。
* **プロジェクト側設計書・仕様書の更新確認**：更新済み（[06.agent-and-skills.md](../../../../docs/02.policy/06.agent-and-skills.md)・[05.agent-config.md](../../../../docs/03.spec/05.agent-config.md)・[06.skills.md](../../../../docs/03.spec/06.skills.md)・[05.worker-models.md](../../../../docs/04.user-guide/05.worker-models.md) を本チケット内で更新済み）。
* **ADR の要否判断**：不要（`aico-manifest.json` 共通スキーマを変更せず既存仕様・方針章への追記で完結し、判断経緯は元議事録および [plan.md](plan.md) 判断ログへ記録済み）。
* **関連記録への導線確認**：確認済み（元議事録 [20261204-015540-discussion-antigravity-subagent-compat](../../../02.discussions/20261204-015540-discussion-antigravity-subagent-compat.md) の `tickets` 配列・本文、および本チケット `discussions`・`## 親子チケット・関連`・`review/index.md` の相互導線を確認済み）。

## 親子チケット・関連

* 元議事録：[20261204-015540-discussion-antigravity-subagent-compat](../../../02.discussions/20261204-015540-discussion-antigravity-subagent-compat.md)
* 関連仕様：[05. エージェント設定・同期・ワーカー仕様](../../../../docs/03.spec/05.agent-config.md)
* 関連方針：[06. エージェント・スキル方針](../../../../docs/02.policy/06.agent-and-skills.md)
* 関連ガイド：[05. おすすめ worker_models 設定例](../../../../docs/04.user-guide/05.worker-models.md)
* 関連実装：[agents_sync.py](../../../../template/management/scripts/_lib/agents_sync.py)
