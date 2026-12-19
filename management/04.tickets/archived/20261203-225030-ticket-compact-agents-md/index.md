---
id: 20261203-225030-ticket-compact-agents-md
title: AGENTS.md のコンパクト化
status: done
created: 2026-12-03 22:50:30
updated: 2026-12-04 00:29:06
phase: closing
phase_status: done
branch: feature/20261203-225030-ticket-compact-agents-md
parent: null
children: []
discussions: []
adrs: []
---

# AGENTS.md のコンパクト化

## 概要

配布原本である `template/AGENTS.md`（AIco 管理ブロック内：現在 70 行・約 3,476 文字）をコンパクト化し、全セッションで読み込まれるコンテキスト消費量と保守コストを削減する。  
各 AI ツールが自動認識するスキルメタデータや `management/01.manual/index.md` と重複する記述（第 3 章「工程別スキル案内表」・第 4 章「ユーザーガイド・マニュアルへの参照」）を整理し、あわせて第 1・2 章の表現スリム化を検討・反映する。

## AC（受け入れ条件）

* [x] `template/AGENTS.md` の第 3 章「工程別スキル案内表」および第 4 章「ユーザーガイド・マニュアルへの参照」の削減・集約方針について人間と合意し、配布原本へ反映していること。
* [x] 第 1 章「AIco の基本原則」および第 2 章「作業開始時の確認手順」について、必須ガードレールを損なわずに簡潔化した文面へ整理し、`template/AGENTS.md` 全体のボリュームを削減していること。
* [x] 変更内容に合わせて仕様書・方針書（`docs/03.spec/05.agent-config.md`、必要に応じて `docs/02.policy/06.agent-and-skills.md` およびユーザーガイド等）の整合性を更新していること。
* [x] 変更後の構成に合わせて自動テスト（`tests/test_user_guide.py` の `template/AGENTS.md` リンク検証等）を更新し、`python3 -m unittest discover -s tests -v` および `uv run management/scripts/doctor.py` が全件通過すること。
* [x] 配布原本と運営領域の分離規約に従い、ルート直下の `AGENTS.md` マーカー内を手作業で直接改造していないこと。

## DoR（着手合意）

* **任せる範囲**：`template/AGENTS.md` のコンパクト化案の作成・反映、関連仕様書・ドキュメント（`docs/`）およびテスト（`tests/`）の更新。
* **未決事項**：
  * 第 3 章「工程別スキル案内表」を全削除して 1 文のスキル利用原則＋チートシート参照へ置換するか、基本スキルのみ残すか
  * 第 4 章「ユーザーガイド・マニュアルへの参照」を `management/01.manual/index.md` の 1 リンクのみへ集約するか
  * 第 1 章（基本原則）・第 2 章（作業開始時の確認手順）の削減幅と、作業開始時の読み込みトリガー条件の整理方針
* **着手合意**：合意済み（2026-12-03）

## 現在地

* **状況**：完了（人間 DoD 承認済み）
* **ブロッカー（確認待ち）**：なし
* **次に取る行動**：`main` へマージ後に一覧再生成・ブランチ削除・`push` を行う

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/02.policy/01.core-concepts.md` |
| `M` | `docs/02.policy/02.glossary-and-overview.md` |
| `M` | `docs/02.policy/06.agent-and-skills.md` |
| `M` | `docs/03.spec/05.agent-config.md` |
| `M` | `template/AGENTS.md` |
| `M` | `tests/test_user_guide.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：AC 全 5 件達成。`template/AGENTS.md` を 70 行・3,475 文字から 22 行・1,247 文字へコンパクト化（行数 -68.6%・文字数 -64.1%）し、独立レビューおよび独立再確認（Round 1：指摘 4 件すべて解消 `done`）、ローカル Linux での `python3 -m unittest discover -s tests -v`（40/40 OK）、`uv run management/scripts/doctor.py`（9/9 OK）、およびルート直下 `AGENTS.md` 未改変を確認した。
* **未検証項目と人の判断結果**：4 ツール実機セッションでの新 `template/AGENTS.md` 運用確認および Windows 検証環境での自動テスト実行は未実施。OS 依存コード・スクリプト本体の変更を含まないため Linux 自動テスト 40/40 OK および独立再確認で代替し、未検証を受け入れて完了とする旨、人間承認済み（2026-12-04）。
* **プロジェクト側設計書・仕様書の更新確認**：更新済み（`docs/03.spec/05.agent-config.md` および `docs/02.policy/{01.core-concepts,02.glossary-and-overview,06.agent-and-skills}.md` を新構成へ整合更新）。
* **ADR の要否判断**：不要（既存の `docs/02.policy/06.agent-and-skills.md`「`AGENTS.md` を短く保つ」方針に沿った重複整理であり、個別判断は `plan.md` 判断ログと `05.agent-config.md` に記録済み）。
* **関連記録への導線確認**：確認済み（議事録・親/子チケット・ADR なし。配布原本・方針・仕様・テストへの相対リンク整備済み、`doctor.py` でリンク切れ 0 件を確認）。

## 親子チケット・関連

* 配布原本：[template/AGENTS.md](../../../../template/AGENTS.md)
* 関連方針：[docs/02.policy/06.agent-and-skills.md](../../../../docs/02.policy/06.agent-and-skills.md)
* 関連仕様：[docs/03.spec/05.agent-config.md](../../../../docs/03.spec/05.agent-config.md)
* 関連テスト：[tests/test_user_guide.py](../../../../tests/test_user_guide.py)
