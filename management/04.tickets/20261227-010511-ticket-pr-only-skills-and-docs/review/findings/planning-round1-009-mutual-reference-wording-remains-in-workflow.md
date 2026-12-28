---
id: planning-round1-009-mutual-reference-wording-remains-in-workflow
title: 相互参照を両側に記録する前提の記述が、対象の仕様書とスキルに残る
status: done
created: 2026-12-27 12:15:06
updated: 2026-12-27 15:18:43
severity: major
reviewer: worker-high
---

# 相互参照を両側に記録する前提の記述が、対象の仕様書とスキルに残る

## 対象

- `management/04.tickets/20261227-010511-ticket-pr-only-skills-and-docs/plan.md:74,81`（5 節・6 節）
- `docs/03.spec/03.workflow.md:78-79`
- `docs/03.spec/06.skills.md:226`
- `template/.agents/skills/aico-discuss/SKILL.md:33`
- 比較基点：`2d5abaa (+uncommitted)`

## 指摘内容と根拠

- `pr-only` では、参照は後から作る側の記録だけに書く（ADR の決定事項 2、`docs/03.spec/02.records-and-templates.md` 2.3 節）。
- `03.workflow.md` 1.4 節は、「議事録の `tickets` とチケットの `discussions` を相互に紐づけて起票する」「チケットの `adrs` と ADR の `tickets` を紐づける」と定めている。`06.skills.md` の `aico-discuss` にも「相互 ID を記録し」、スキル本文にも「相互 ID を紐づけ」とある。いずれも `pr-only` と矛盾する。
- 計画の `03.workflow.md` の変更は中断と再開の手順だけで、`aico-discuss` の変更箇所にも参照の書き方がない。AC 4 は `03.workflow.md` から矛盾する記述をなくすよう求めているため、このままでは満たせない。

### 推奨する直し方

- 6 節の `03.workflow.md` に、1.4 節の参照方向の修正を加える。
- 5 節の `aico-discuss` に、相互 ID の紐づけの修正を加える。`06.skills.md` の同じ記述も合わせて直す。
- 文は「参照の記録方法は統合ポリシーに従う」とし、詳細は `02.records-and-templates.md` 2.3 節へ任せると短くなる。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：推奨のとおり、参照の記録方法は統合ポリシーに従う書き方に直す。

## 修正内容

- **修正概要**：`plan.md` 6 節の `03.workflow.md` に 1.4 節の修正を、5 節の `aico-discuss` に相互参照の書き方を加えた。`06.skills.md` の同じ記述も、6 節に明記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `plan.md` 6 節に `03.workflow.md` 1.4 節と `06.skills.md` の「相互 ID を記録し」の修正が、5 節に `aico-discuss` の相互参照の書き方が加わった。
  - 参照先とする `02.records-and-templates.md` 2.3 節は、統合ポリシー別の記録方法を定めており、参照先として正しい。
  - 対象の仕様書とスキルを「相互」で検索し、指摘した 3 か所がすべて計画の対象に入っていることを確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：スキルと文書への反映は実装後に確認する。Windows 11 では確認していない。
