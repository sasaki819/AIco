---
id: 20261204-220008-ticket-skill-project-override-overlay
title: スキル別プロジェクト固有オーバーレイ自動注入機構の導入
status: open
created: 2026-12-04 22:00:08
updated: 2026-12-04 22:00:08
phase: drafting
phase_status: working
branch: feature/20261204-220008-ticket-skill-project-override-overlay
parent: null
children: []
discussions: [20261204-124630-discussion-skill-customization-and-write-markdown]
adrs: [20261204-215304-adr-skill-customization-and-optional-skills]
---

# スキル別プロジェクト固有オーバーレイ自動注入機構の導入

## 概要

ADR（`20261204-215304-adr-skill-customization-and-optional-skills`）にもとづき、AIco 由来領域（`.agents/skills/aico-*`）を直接改造せずに、スキル単位でプロジェクト固有の追記・上書きルール（GitHub Issues 運用強制、独自 ADR 基準、レビュー使用モデル／独自サブエージェント委譲指定など）を適用できるオーバーレイ自動注入機構を導入する。

## AC（受け入れ条件）

* [ ] 導入先が `<management_root>/custom/skills/<skill-name>.md` へ配置したスキル別オーバーレイを、`sync_agents.py` が対応する `.agents/skills/<skill-name>/SKILL.md` の専用マーカー領域（`<!-- AICO:OVERRIDE:BEGIN -->` 〜 `<!-- AICO:OVERRIDE:END -->`）へ自動注入し、有効な全ツール同期先（`.claude/skills/`・`.github/skills/`）へ反映できること
* [ ] オーバーレイが存在しないスキルにはマーカー領域を追加せず、削除されたオーバーレイは次回の `sync_agents.py` 実行時に `SKILL.md` からクリーンに除去されること（べき等性および `--dry-run` 対応を含む）
* [ ] `installer/upgrade.py` が `<management_root>/custom/skills/` をプロジェクト固有領域として保護し、スキル原本の差し替え後にオーバーレイを再注入して設定を維持できること
* [ ] `doctor.py` がオーバーレイ注入のドリフト（未同期・マーカー破損・存在しないまたは `optional_skills` で無効化されたスキル名向けオーバーレイ配置の警告等）を検知できること
* [ ] 仕様書（`docs/03.spec/`）およびユーザーガイド（`docs/04.user-guide/`・`template/management/01.manual/`）に、オーバーレイの記述例（GitHub Issues 連携・ADR 基準・レビュー時の独自サブエージェント委譲を含む）が整備されていること
* [ ] 単体・結合・アップグレードテストが追加され、`python3 -m unittest discover -s tests -v` が全件通過すること

## DoR（着手合意）

* **任せる範囲**：配布原本（`template/`・`installer/`・`docs/`・`tests/`）の設計・実装・テスト（ルート直下の運営領域への自己適用はリリース工程で行う）
* **未決事項**：
  * マーカー未配置の原本 `SKILL.md` に対する注入位置（末尾付与）と改行正規化の細部（計画フェーズで合意）
  * 存在しないスキル名や無効化済みオプショナルスキルに対応するオーバーレイが置かれている場合の `doctor.py` 判定レベル（`WARN` 想定、計画フェーズで合意）
* **着手合意**：未合意

## 現在地

* **状況**：起票完了
* **ブロッカー（確認待ち）**：なし（前提整理として先行チケット `20261204-220008-ticket-optional-skills-and-write-markdown` のマージ後に着手することを推奨）
* **次に取る行動**：先行チケット完了後に DoR を確認し `aico-ticket-start` で作業ブランチを作成する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

変更されたプロジェクト資産はない。

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：
* **未検証項目と人の判断結果**：なし
* **プロジェクト側設計書・仕様書の更新確認**：未確認（不要時は理由を記載する）
* **ADR の要否判断**：対応済み（[20261204-215304-adr-skill-customization-and-optional-skills.md](../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)）
* **関連記録への導線確認**：未確認

## 親子チケット・関連

* 議事録：[20261204-124630-discussion-skill-customization-and-write-markdown.md](../../02.discussions/20261204-124630-discussion-skill-customization-and-write-markdown.md)
* ADR：[20261204-215304-adr-skill-customization-and-optional-skills.md](../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)
* 先行関連チケット：[20261204-220008-ticket-optional-skills-and-write-markdown](../20261204-220008-ticket-optional-skills-and-write-markdown/index.md)
