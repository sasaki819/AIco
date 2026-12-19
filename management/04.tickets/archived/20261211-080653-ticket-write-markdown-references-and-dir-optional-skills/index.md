---
id: 20261211-080653-ticket-write-markdown-references-and-dir-optional-skills
title: aico-write-markdown の references 分離とディレクトリ型オプショナルスキル対応
status: done
created: 2026-12-11 08:06:53
updated: 2026-12-14 01:04:27
phase: closing
phase_status: done
branch: feature/20261211-080653-ticket-write-markdown-references-and-dir-optional-skills
parent: null
children: []
discussions:
  - 20261208-135810-discussion-context-window-and-subagent-usage
adrs:
  - 20261211-080644-adr-context-optimization-and-subagent-policy
---

# aico-write-markdown の references 分離とディレクトリ型オプショナルスキル対応

## 概要

反復読込される `aico-write-markdown`（現行 176 行 / 9,581B）を、コア規約の `SKILL.md` と詳細手本の `references/writing-guide.md` へ 2 層分離する。  
あわせて、`sync_agents.py`・`doctor.py`・インストーラをディレクトリ型オプショナルスキルへ対応させる。

## AC（受け入れ条件）

* [x] `aico-write-markdown` が `template/management/templates/optional-skills/aico-write-markdown/` 配下の `SKILL.md` と `references/writing-guide.md` へ分離されていること
* [x] `SKILL.md` がコア規約中心（目安 65〜75 行）へ圧縮され、定型記録では `references/` を読まず新規長文執筆・推敲時のみ参照する分岐条件が明記されていること
* [x] `sync_agents.py`・`doctor.py`・`installer/` がディレクトリ型オプショナルスキルの再帰同期・無効化削除・診断・オーバーレイ注入に対応していること
* [x] 単一 `.md` 形式のオプショナルスキルと共存でき、旧 `optional-skills/aico-write-markdown.md` からのアップグレード時に旧ファイル残存やエラーが起きないこと
* [x] 関連仕様書・マニュアルが更新され、`python3 -m unittest discover -s tests -v` が全件通過すること

## DoR（着手合意）

* **任せる範囲**：ディレクトリ型オプショナルスキルの設計・実装、`aico-write-markdown` の分離、関連スクリプト・仕様書・テストの更新
* **未決事項**：解消済み（本チケットを先行実施し、`20261211-080653-ticket-compact-script-json-and-dedup-output` は本チケットマージ後に直列実施する）
* **着手合意**：合意済み（2026-12-12）

## 現在地

* **状況**：完了確定（`done / closing / done`）
* **ブロッカー（確認待ち）**：なし
* **次に取る行動**：作業ブランチのコミットおよび `main` マージ・統合後一覧再生成を行う

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/03.spec/05.agent-config.md` |
| `M` | `docs/03.spec/06.skills.md` |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/03.spec/08.adoption-and-migration.md` |
| `M` | `installer/install.py` |
| `M` | `installer/upgrade.py` |
| `M` | `template/management/scripts/_lib/agents_sync.py` |
| `M` | `template/management/scripts/doctor.py` |
| `D` | `template/management/templates/optional-skills/aico-write-markdown.md` |
| `A` | `template/management/templates/optional-skills/aico-write-markdown/SKILL.md` |
| `A` | `template/management/templates/optional-skills/aico-write-markdown/references/writing-guide.md` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lib.py` |
| `M` | `tests/test_lifecycle.py` |
| `M` | `tests/test_user_guide.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：
  * AC 1・2：`template/management/templates/optional-skills/aico-write-markdown/SKILL.md`（73 行・参照分岐明記）と `references/writing-guide.md`（97 行）へ分離し旧 `aico-write-markdown.md` を削除。`test_write_markdown_two_layer_structure_and_quality` および独立レビュー・再確認で UTF-8/LF・構造警告 0 件・相対リンク実在を確認済み。
  * AC 3・4：`_lib/agents_sync.py`・`doctor.py`・`installer/install.py`・`installer/upgrade.py` をディレクトリ型オプショナルスキル（単一 `.md` 共存・両存競合 fail-closed・再帰同期・`SKILL.md` 限定オーバーレイ注入・孤児および空サブディレクトリ掃除・旧 `.md` からのアップグレード削除）へ対応。独立実装レビュー（round1 指摘 2 件修正・独立再確認で全件解消・新規指摘 0 件）を完了。
  * AC 5：`docs/03.spec/{05,06,07,08}.md` を更新し、`docs/04.user-guide/` と `template/management/01.manual/` の矛盾なし・完全一致を確認。自動テストは Linux（Python 3.14.4）65/65 OK、Windows 11 VM（管理者権限・Python 3.15.2 / `uv` 0.13.10）65/65 OK、Windows 11 VM（通常ユーザー `gsudo -i Medium`）OK（シンボリックリンク権限 `WinError 1314` のみ仕様通りスキップ）、`doctor.py` OK=9 / WARN=0 / ERROR=0 を確認済み。
* **未検証項目と人の判断結果**：AI エージェント実運用時の `references/writing-guide.md` 参照分岐挙動（ADR 見直し条件で継続観察対象）、実ネットワーク経由の HTTPS 取得（変更対象外・模擬 bare リポジトリで検証済み）。人間承認済み（2026-12-14：受け入れて完了確定）。
* **プロジェクト側設計書・仕様書の更新確認**：更新済み（`docs/03.spec/05.agent-config.md`・`06.skills.md`・`07.scripts.md`・`08.adoption-and-migration.md`）。`docs/04.user-guide/`・`template/management/01.manual/` は `optional-skills/` 単位記述のみで矛盾なし・完全一致を確認済み。
* **ADR の要否判断**：新規 ADR 不要（本設計は承認済み ADR [20261211-080644-adr-context-optimization-and-subagent-policy.md](../../../03.adr/20261211-080644-adr-context-optimization-and-subagent-policy.md) および [20261204-215304-adr-skill-customization-and-optional-skills.md](../../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md) の決定事項の範囲内）。
* **関連記録への導線確認**：確認済み（議事録・ADR 2 件・関連チケット 2 件の相対リンクおよび frontmatter 相互参照が `doctor.py` ERROR=0 / WARN=0 で整合）。

## 親子チケット・関連

* 議事録：[20261208-135810-discussion-context-window-and-subagent-usage.md](../../../02.discussions/20261208-135810-discussion-context-window-and-subagent-usage.md)
* ADR：[20261211-080644-adr-context-optimization-and-subagent-policy.md](../../../03.adr/20261211-080644-adr-context-optimization-and-subagent-policy.md)
* 関連 ADR：[20261204-215304-adr-skill-customization-and-optional-skills.md](../../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)
* 関連チケット（`sync_agents.py` 競合回避のため直列実施推奨）：[20261211-080653-ticket-compact-script-json-and-dedup-output](../20261211-080653-ticket-compact-script-json-and-dedup-output/index.md) / [20261211-080653-ticket-context-policy-subagent-and-session-reset](../20261211-080653-ticket-context-policy-subagent-and-session-reset/index.md)
