---
id: planning-round1-009-commit-timing-for-runbook-findings
title: Runbook 実施記録の指摘を修正したとき、いつコミットするかがわからない
status: in-progress
created: 2026-12-29 13:12:19
updated: 2026-12-29 13:51:08
severity: minor
reviewer: worker-high
---

# Runbook 実施記録の指摘を修正したとき、いつコミットするかがわからない

## 対象

- `plan.md:57-63`（3.1 節）、`plan.md:83`（3.3 節）
- `template/.agents/skills/aico-review-fix/SKILL.md` の前提条件（Runbook 実施記録も対象にする）
- `template/management/templates/optional-skills/aico-runbook-run.md`
- 比較基点：`54cfce6 (+uncommitted)`

## 指摘内容と根拠

- 計画は、修正を「クロージングで、ほかの変更とまとめてコミットしてよい」と書く。`aico-review-fix` は Runbook 実施記録の指摘も対象にするが、実施記録には `phase` がなく、クロージングもない。
- 完了を確定する `aico-runbook-run` にも、コミットの案内がない。3.3 節の変更にも含まれていない。
- このため、実施記録の指摘を直した場合は、計画どおりに直しても、いつコミットするかがわからない。AC 8 は、チケットの指摘に限っていない。

### 推奨する直し方

- 3.1 節に、「Runbook 実施記録では、`aico-runbook-run` で完了を確定した後に、まとめてコミットしてよい」を加える。
- `aico-runbook-run` にも、完了を確定した後のコミットの案内を書く（`pr-only` では、続けて PR / MR で統合する）。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - Runbook 実施記録の指摘では、コミットの時期がわからないままになるため、直す。
  - `aico-runbook-run` で完了を確定した後に、まとめてコミットしてよいと書く。

## 修正内容

<!-- 実施した修正の概要と関連コミットを記録する -->

## 独立再確認結果

<!-- 独立コンテキストでの再確認結果、実行環境、未確認事項を記録する -->
