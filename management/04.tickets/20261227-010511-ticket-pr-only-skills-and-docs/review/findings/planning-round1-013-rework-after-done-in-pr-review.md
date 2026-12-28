---
id: planning-round1-013-rework-after-done-in-pr-review
title: 完了確定後に PR / MR で修正を求められた場合の進め方がない
status: done
created: 2026-12-27 12:15:06
updated: 2026-12-27 15:18:43
severity: minor
reviewer: worker-high
---

# 完了確定後に PR / MR で修正を求められた場合の進め方がない

## 対象

- `management/04.tickets/20261227-010511-ticket-pr-only-skills-and-docs/plan.md:50,60`（4 節の `aico-ticket-close`・`aico-ticket-status`）
- `template/management/scripts/_lib/validation.py:468-473`
- `template/.agents/skills/aico-review/SKILL.md:20`
- 比較基点：`2d5abaa (+uncommitted)`

## 指摘内容と根拠

- `pr-only` では、作業ブランチで完了を確定してから PR / MR を出す。そのため、PR / MR 上の指摘は、チケットが `done` になった後に届く。
- この状態から修正に戻る手順が計画にない。`aico-review` と `aico-review-fix` は `status: in-progress` を前提とするため、そのままでは使えない。
- 模擬リポジトリでは、`done` のチケットにも指摘を記録できたが、`doctor.py` が「未解決指摘が残っています」の `ERROR` を出した。状態を `closing / fixing` へ戻すには `--force` が必要で、戻した後は `aico-review-fix` が推奨された。

### 推奨する直し方

- `aico-ticket-close` と新しいガイドページに、差し戻し時の手順（人間の承認を得て `--force` で `closing / fixing` へ戻し、修正と再確認の後に完了を確定し直す）を加える。
- 記録を残さない軽微な修正を `done` のまま行ってよいかも、あわせて定める。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：動作や AC に影響しない修正（誤字など）は、完了のまま直してよい。それ以外は、人間の承認を得て修正中の状態へ戻し、修正と再確認の後に完了を確定し直す。

## 修正内容

- **修正概要**：`plan.md` 4.2 節に、完了後に PR / MR で修正を求められた場合の進め方を加えた。7 節の新しいページ、手順の検査、独立ワーカーの確認にも反映した。
- **検証**：模擬リポジトリ（Linux・Python 3.14.4）で、手順が現在のスクリプトのまま成り立つことを確認した（`notes/001-pr-only-flow-check.md`）。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `plan.md` 4.2 節に、完了のまま直してよい範囲と、`--force` で `closing / working` へ戻す手順がある。人間の決定と一致する。`aico-review` の人間レビュー記録モードは `working` から始められるため、手順はつながる。
  - 模擬リポジトリで、完了、差し戻し、指摘の記録、修正中、再確認中、完了の確定し直しまでを通した。推奨スキルは `aico-ticket-close`・`aico-review-fix`・`aico-review-recheck` の順に正しく出て、統合後も診断エラーはなかった。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：実際の GitHub / GitLab での PR / MR 操作（squash マージで模擬）と Windows 11 での動作。
