---
id: implementation-round1-003-policy-stale-agents-description
title: 関連ポリシー文書に旧 AGENTS.md 構成の表現が残存している
status: done
created: 2026-12-03 23:45:06
updated: 2026-12-03 23:56:53
severity: minor
reviewer: research-subagent
---

# 関連ポリシー文書に旧 AGENTS.md 構成の表現が残存している

## 対象

* 対象ファイル：`docs/02.policy/01.core-concepts.md`（L54）、`docs/02.policy/02.glossary-and-overview.md`（L82）
* 比較基点：`5f2c66c`（`main`）

## 指摘内容と根拠

`docs/02.policy/06.agent-and-skills.md` は新構成（共通規約・行動ガードレール・スキル利用方針とマニュアル目次への案内）へ更新済みだが、`01.core-concepts.md` L54 に「全作業に共通する規約、工程の全体構造、参照すべきスキルへの案内」、`02.glossary-and-overview.md` L82 に「プロジェクト共通の原則・全体構造・スキルへの案内」という旧構成由来の表現が残存している。

* **修正提案**：上記 2 箇所のコンテキストファイル説明を `06.agent-and-skills.md` の表記と揃える。

## 採否判断（人間選別）

* **採否**：採用（`in-progress`、2026-12-03 人間承認）
* **理由**：ポリシー文書間の表記揺れを解消し、`06.agent-and-skills.md` と一貫性を保つため。

## 修正内容

* **修正概要**：`docs/02.policy/01.core-concepts.md`（L54）および `docs/02.policy/02.glossary-and-overview.md`（L82）のコンテキストファイル役割説明を、`06.agent-and-skills.md` と揃えて「行動ガードレール・スキル利用方針・マニュアル目次への案内」へ更新した。
* **関連コミット**：未コミット（作業ブランチ `feature/20261203-225030-ticket-compact-agents-md` の作業ツリーに反映済み）

## 独立再確認結果

* **判定**：解消（`done`、独立再確認 Round 1）
* **確認根拠**：`docs/02.policy/01.core-concepts.md` L54 および `docs/02.policy/02.glossary-and-overview.md` L82 が `06.agent-and-skills.md` と統一された表現へ更新されていることを実物照合で確認。
* **実行環境・未確認事項**：Linux 独立読み取り専用ワーカー（コマンド実行は親セッションで代替確認済み）。
