---
id: 20261204-220008-ticket-optional-skills-and-write-markdown
title: aico-write-markdown 刷新・優先順位明文化および optional_skills の導入
status: done
created: 2026-12-04 22:00:08
updated: 2026-12-05 20:27:37
phase: closing
phase_status: done
branch: feature/20261204-220008-ticket-optional-skills-and-write-markdown
parent: null
children: []
discussions:
  - 20261204-124630-discussion-skill-customization-and-write-markdown
adrs:
  - 20261204-215304-adr-skill-customization-and-optional-skills
---

# aico-write-markdown 刷新・優先順位明文化および optional_skills の導入

## 概要

ADR（`20261204-215304-adr-skill-customization-and-optional-skills`）にもとづき、プロジェクト固有の規約・スキルと AIco 組み込みスキルの二重適用を防止する仕組みおよび `aico-write-markdown` の改名・刷新を実装する。  
対象は「3 段階優先順位の明文化」「`aico-markdown-write` から `aico-write-markdown` への改名および Vault 最新 `AI向けMarkdown文書作成ルール` 反映」「`aico-manifest.json` の `optional_skills`（6 スキル・`true`/`false`）と退避原本（`management/templates/optional-skills/`）の導入」とする。

## AC（受け入れ条件）

* [x] `template/AGENTS.md` および各 `aico-*` スキルに「プロジェクト固有 ＞ AIco 組み込み ＞ 個人設定」の 3 段階優先順位と二重適用禁止が明文化されていること
* [x] `template/.agents/skills/aico-markdown-write/` が `aico-write-markdown/` へ改名され、Vault 最新 `AI向けMarkdown文書作成ルール` ベース＋AIco 固有技術要件（UTF-8/LF・H1 単一・コードブロック言語識別子・Mermaid 二重引用符・管理記録リンクと frontmatter 不変 ID）へ刷新されていること
* [x] 他スキル（旧 `aico-markdown-write` 参照箇所 10 スキル）・仕様書・ユーザーガイド・チートシートの参照がすべて `aico-write-markdown`（プロジェクト固有規約優先、未定義時に適用）へ更新されていること
* [x] `template/management/aico-manifest.json` に `optional_skills`（`aico-write-markdown` / `aico-ticket-pr` / `aico-create-runbook` / `aico-runbook-run` / `aico-archive` / `aico-feedback`、既定すべて `true`）が追加され、`template/management/templates/optional-skills/<skill-name>.md` に退避原本が配置されていること
* [x] `init.py`・`sync_agents.py`・`doctor.py`・`installer/install.py`・`installer/upgrade.py` が `optional_skills` に対応し、`false` 指定スキルの除外・再有効化（オフライン現行版復元）・`upgrade` 時の設定維持および旧 `aico-markdown-write` からの移行が正常に動作すること
* [x] 既存導入先の `aico-manifest.json` へ `optional_skills` 既定値を補完する後方互換マイグレーション（または移行処理）と検証テストが整備され、`python3 -m unittest discover -s tests -v` が全件通過すること

## DoR（着手合意）

* **任せる範囲**：配布原本（`template/`・`installer/`・`docs/`・`tests/`）の設計・実装・テスト（ルート直下の運営領域への自己適用はリリース工程で行う）
* **未決事項**：
  * `init.py` の対話ウィザードおよび CLI オプションで `optional_skills` をどのように指定・変更させるかの細部（計画フェーズで合意）
  * 既存導入先からのマイグレーションを `upgrade.py` の後方互換補完とするか版別マイグレーションスクリプトとするか（計画フェーズで合意）
* **着手合意**：合意済み（2026-12-04、人間承認）

## 現在地

* **状況**：作業ブランチ側の完了確認・人間承認および `status: done`（`closing / done`）確定を完了
* **ブロッカー（確認待ち）**：なし
* **次に取る行動**：作業ブランチの変更をコミットし、必要に応じて `aico-ticket-pr` で PR/MR 文面を作成のうえ統合ブランチ（`main`）へ反映し、統合ブランチ側で `rebuild_indexes.py` を実行する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/01.tips/ai-agent-tips.md` |
| `M` | `docs/03.spec/01.directory-and-naming.md` |
| `M` | `docs/03.spec/05.agent-config.md` |
| `M` | `docs/03.spec/06.skills.md` |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/03.spec/08.adoption-and-migration.md` |
| `M` | `docs/04.user-guide/01.getting-started.md` |
| `M` | `docs/04.user-guide/03.cheatsheet.md` |
| `M` | `docs/04.user-guide/04.user-guide.md` |
| `M` | `installer/install.py` |
| `M` | `installer/upgrade.py` |
| `D` | `template/.agents/skills/aico-archive/SKILL.md` |
| `M` | `template/.agents/skills/aico-create-adr/SKILL.md` |
| `D` | `template/.agents/skills/aico-create-runbook/SKILL.md` |
| `M` | `template/.agents/skills/aico-create-ticket/SKILL.md` |
| `M` | `template/.agents/skills/aico-discuss/SKILL.md` |
| `D` | `template/.agents/skills/aico-feedback/SKILL.md` |
| `D` | `template/.agents/skills/aico-markdown-write/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-fix/SKILL.md` |
| `M` | `template/.agents/skills/aico-review/SKILL.md` |
| `D` | `template/.agents/skills/aico-runbook-run/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-plan/SKILL.md` |
| `D` | `template/.agents/skills/aico-ticket-pr/SKILL.md` |
| `M` | `template/AGENTS.md` |
| `M` | `template/management/01.manual/01.getting-started.md` |
| `M` | `template/management/01.manual/03.cheatsheet.md` |
| `M` | `template/management/01.manual/04.user-guide.md` |
| `M` | `template/management/aico-manifest.json` |
| `M` | `template/management/scripts/_lib/agents_sync.py` |
| `M` | `template/management/scripts/_lib/manifest.py` |
| `M` | `template/management/scripts/doctor.py` |
| `M` | `template/management/scripts/init.py` |
| `A` | `template/management/templates/optional-skills/aico-archive.md` |
| `A` | `template/management/templates/optional-skills/aico-create-runbook.md` |
| `A` | `template/management/templates/optional-skills/aico-feedback.md` |
| `A` | `template/management/templates/optional-skills/aico-runbook-run.md` |
| `A` | `template/management/templates/optional-skills/aico-ticket-pr.md` |
| `A` | `template/management/templates/optional-skills/aico-write-markdown.md` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lib.py` |
| `M` | `tests/test_lifecycle.py` |
| `M` | `tests/test_user_guide.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：全 6 件達成（Linux / Python 3.14.4 にて `python3 -m unittest discover -s tests -v` 全 46 件 OK、`uv run management/scripts/doctor.py --json` OK=9 / WARN=0 / ERROR=0、実装レビュー round1 指摘 4 件すべて修正・独立再確認で解消 `done`）  
  * AC1：`template/AGENTS.md`・関連 10 スキルすべて・`aico-write-markdown.md` へ 3 段階優先順位と二重適用禁止を明文化（`tests/test_user_guide.py` 通過）  
  * AC2：`aico-markdown-write` を削除し、Vault 最新ルール＋AIco 技術要件で刷新した単一原本 `template/management/templates/optional-skills/aico-write-markdown.md` を配置  
  * AC3：関連 10 スキル・仕様書 5 件・ユーザーガイド 3 件・テンプレートマニュアル 3 件・Tips 1 件の参照を `aico-write-markdown` へ統一（旧名残存 0 件）  
  * AC4：`template/management/aico-manifest.json` へ `optional_skills`（6 スキル・既定すべて `true`）を追加し、退避原本 6 件を配置  
  * AC5：`init.py`・`agents_sync.py`・`doctor.py`・`installer/install.py`・`installer/upgrade.py` の `optional_skills` 対応（除外・オフライン再有効化・`upgrade` 設定維持・旧名撤去・回帰テスト含む）を検証済み  
  * AC6：`installer/upgrade.py` での旧版未記載キー後方互換補完（明示 `null` はエラー検出）および全 46 ユニットテスト通過を確認済み  
* **未検証項目と人の判断結果**：Windows 実機環境での `.bat` ラッパー・対話プロンプト動作は未確認（今回の変更は OS 依存レイヤーに触れておらず Linux 自動テスト 46 件で代替確認済みのため、人間承認のうえ受け入れて完了確定・2026-12-05）。ルート運営領域への自己適用およびバージョン更新は DoR の通りリリース Runbook へ引き継ぎ  
* **プロジェクト側設計書・仕様書の更新確認**：更新済み（`docs/03.spec/` 5 件、`docs/04.user-guide/` 3 件、`template/management/01.manual/` 3 件、`docs/01.tips/ai-agent-tips.md`）  
* **ADR の要否判断**：対応済み（[20261204-215304-adr-skill-customization-and-optional-skills.md](../../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)）  
* **関連記録への導線確認**：議事録（[20261204-124630-discussion-skill-customization-and-write-markdown.md](../../../02.discussions/20261204-124630-discussion-skill-customization-and-write-markdown.md)）・ADR・後続チケット（[20261204-220008-ticket-skill-project-override-overlay](../20261204-220008-ticket-skill-project-override-overlay/index.md)）のすべてと双方向リンクを確認済み

## 親子チケット・関連

* 議事録：[20261204-124630-discussion-skill-customization-and-write-markdown.md](../../../02.discussions/20261204-124630-discussion-skill-customization-and-write-markdown.md)
* ADR：[20261204-215304-adr-skill-customization-and-optional-skills.md](../../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)
* 後続関連チケット：[20261204-220008-ticket-skill-project-override-overlay](../20261204-220008-ticket-skill-project-override-overlay/index.md)
