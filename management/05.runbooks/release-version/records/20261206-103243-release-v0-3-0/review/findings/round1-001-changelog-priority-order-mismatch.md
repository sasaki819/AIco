---
id: round1-001-changelog-priority-order-mismatch
title: CHANGELOG.md の 3 段階優先順位の記述が実物仕様と矛盾している
status: done
created: 2026-12-06 10:39:50
updated: 2026-12-06 12:13:11
severity: major
reviewer: Independent Release Reviewer (research)
---

# CHANGELOG.md の 3 段階優先順位の記述が実物仕様と矛盾している

## 対象

* 対象ファイル：`CHANGELOG.md:15`
* 比較基点：`4e4608a`

## 指摘内容と根拠

### 指摘内容

`CHANGELOG.md` の `v0.3.0` エントリにおける 3 段階優先順位の記載が、「ユーザー明示指示 ＞ プロジェクト固有ルール ＞ AIco 標準規約」となっており、実物仕様と矛盾している。

### 根拠

* `template/AGENTS.md:13`、`docs/03.spec/05.agent-config.md:40`、`template/management/01.manual/04.user-guide.md:145`（Q6）、および ADR `20261204-215304-adr-skill-customization-and-optional-skills.md` で定められた実際の 3 段階優先順位は「**プロジェクト固有 ＞ AIco 組み込み規約・スキル ＞ 個人（ユーザーレベル）設定・スキル**」（および同目的重複時の二重適用禁止）である。

### 推奨修正案

* 「規約・スキルの 3 段階優先順位（プロジェクト固有 ＞ AIco 組み込み規約・スキル ＞ 個人（ユーザーレベル）設定・スキル）および二重適用禁止を `AGENTS.md`・関連スキル・ユーザーガイドへ明文化した」へ修正する。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-06 人間承認）
* **理由**：公式変更履歴における 3 段階優先順位の事実誤記を解消し、実物仕様（プロジェクト固有 ＞ AIco 組み込み規約・スキル ＞ 個人（ユーザーレベル）設定・スキル）と一致させるため。

## 修正内容

* **修正概要**：`CHANGELOG.md` の 3 段階優先順位記述を「プロジェクト固有 ＞ AIco 組み込み規約・スキル ＞ 個人（ユーザーレベル）設定・スキル（および同目的重複時の二重適用禁止）」へ修正した。
* **関連コミット**：作業ツリー未コミット差分（比較基点 `4e4608a`）

## 独立再確認結果

* **判定**：解消（`done`、2026-12-06 独立再確認）
* **確認根拠**：`CHANGELOG.md:16` の 3 段階優先順位記述が `template/AGENTS.md:13`・`docs/03.spec/05.agent-config.md:38`・`06.skills.md:62`・`04.user-guide.md:145` と完全一致することを確認。
* **実行環境**：独立ワーカー（`research`）実物静的精読＋親セッション（Linux / Python 3.14.4 / `uv` 0.13.8）での `unittest` 52/52 OK
* **未確認事項**：段階 3 自己適用・Windows 11 実機検証（手順 4 で実施予定）
