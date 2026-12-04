---
id: 20261204-220008-ticket-optional-skills-and-write-markdown
title: aico-write-markdown 刷新・優先順位明文化および optional_skills の導入
status: open
created: 2026-12-04 22:00:08
updated: 2026-12-04 22:00:08
phase: drafting
phase_status: working
branch: feature/20261204-220008-ticket-optional-skills-and-write-markdown
parent: null
children: []
discussions: [20261204-124630-discussion-skill-customization-and-write-markdown]
adrs: [20261204-215304-adr-skill-customization-and-optional-skills]
---

# aico-write-markdown 刷新・優先順位明文化および optional_skills の導入

## 概要

ADR（`20261204-215304-adr-skill-customization-and-optional-skills`）にもとづき、プロジェクト固有の規約・スキルと AIco 組み込みスキルの二重適用を防止する仕組みおよび `aico-write-markdown` の改名・刷新を実装する。  
対象は「3 段階優先順位の明文化」「`aico-markdown-write` から `aico-write-markdown` への改名および Vault 最新 `AI向けMarkdown文書作成ルール` 反映」「`aico-manifest.json` の `optional_skills`（6 スキル・`true`/`false`）と退避原本（`management/templates/optional-skills/`）の導入」とする。

## AC（受け入れ条件）

* [ ] `template/AGENTS.md` および各 `aico-*` スキルに「プロジェクト固有 ＞ AIco 組み込み ＞ 個人設定」の 3 段階優先順位と二重適用禁止が明文化されていること
* [ ] `template/.agents/skills/aico-markdown-write/` が `aico-write-markdown/` へ改名され、Vault 最新 `AI向けMarkdown文書作成ルール` ベース＋AIco 固有技術要件（UTF-8/LF・H1 単一・コードブロック言語識別子・Mermaid 二重引用符・管理記録リンクと frontmatter 不変 ID）へ刷新されていること
* [ ] 他スキル（旧 `aico-markdown-write` 参照箇所 10 スキル）・仕様書・ユーザーガイド・チートシートの参照がすべて `aico-write-markdown`（プロジェクト固有規約優先、未定義時に適用）へ更新されていること
* [ ] `template/management/aico-manifest.json` に `optional_skills`（`aico-write-markdown` / `aico-ticket-pr` / `aico-create-runbook` / `aico-runbook-run` / `aico-archive` / `aico-feedback`、既定すべて `true`）が追加され、`template/management/templates/optional-skills/<skill-name>.md` に退避原本が配置されていること
* [ ] `init.py`・`sync_agents.py`・`doctor.py`・`installer/install.py`・`installer/upgrade.py` が `optional_skills` に対応し、`false` 指定スキルの除外・再有効化（オフライン現行版復元）・`upgrade` 時の設定維持および旧 `aico-markdown-write` からの移行が正常に動作すること
* [ ] 既存導入先の `aico-manifest.json` へ `optional_skills` 既定値を補完する後方互換マイグレーション（または移行処理）と検証テストが整備され、`python3 -m unittest discover -s tests -v` が全件通過すること

## DoR（着手合意）

* **任せる範囲**：配布原本（`template/`・`installer/`・`docs/`・`tests/`）の設計・実装・テスト（ルート直下の運営領域への自己適用はリリース工程で行う）
* **未決事項**：
  * `init.py` の対話ウィザードおよび CLI オプションで `optional_skills` をどのように指定・変更させるかの細部（計画フェーズで合意）
  * 既存導入先からのマイグレーションを `upgrade.py` の後方互換補完とするか版別マイグレーションスクリプトとするか（計画フェーズで合意）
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
* **ADR の要否判断**：対応済み（[20261204-215304-adr-skill-customization-and-optional-skills.md](../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)）
* **関連記録への導線確認**：未確認

## 親子チケット・関連

* 議事録：[20261204-124630-discussion-skill-customization-and-write-markdown.md](../../02.discussions/20261204-124630-discussion-skill-customization-and-write-markdown.md)
* ADR：[20261204-215304-adr-skill-customization-and-optional-skills.md](../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)
* 後続関連チケット：[20261204-220008-ticket-skill-project-override-overlay](../20261204-220008-ticket-skill-project-override-overlay/index.md)
