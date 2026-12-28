---
id: planning-round1-008-overlap-check-changes-local-update
title: 重なりの事前確認の追加が `pr-only` に限定されず、`local-update` の手順を変える
status: done
created: 2026-12-27 12:15:06
updated: 2026-12-27 15:18:43
severity: major
reviewer: worker-high
---

# 重なりの事前確認の追加が `pr-only` に限定されず、`local-update` の手順を変える

## 対象

- `management/04.tickets/20261227-010511-ticket-pr-only-skills-and-docs/plan.md:43,67`（3 節・5 節の `aico-ticket-start`）
- `docs/02.policy/04.process-definition.md:59-60`
- `docs/03.spec/04.branching.md:120`
- 比較基点：`2d5abaa (+uncommitted)`

## 指摘内容と根拠

- 計画は、`aico-ticket-start` で「PR / MR 一覧と未マージの作業ブランチも確認する」としているが、`pr-only` の場合だけとは書いていない。1 節と AC 6 は、`local-update` で変えるのは「未達成の AC の扱い」だけと定めており、食い違う。
- `local-update` では起票が統合ブランチにあるため、並行中のチケットは今も一覧から見つけられる。確認を追加する理由がない。
- ポリシーは「他の作業ブランチを全件調査することは求めない」、仕様書は「他作業ブランチの全走査は要求しない」と定めている。確認する範囲を書かないと、`pr-only` でもこの規定に反する手順と読める。

### 推奨する直し方

- 対象を `pr-only` の場合だけと明記する。
- 確認する範囲は「PR / MR 一覧と作業ブランチの一覧（名前）を見て、重なりそうなものだけ内容を確認する」とし、全件調査を求めない書き方にする。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：推奨のとおり、`pr-only` の場合だけの確認とし、全件調査を求めない書き方にする。

## 修正内容

- **修正概要**：`plan.md` 3 節で、`pr-only` の場合だけの追加であることを明記し、重なりそうなものだけを確認して、全件の調査は求めない書き方にした。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `plan.md` 3 節で、重なりの事前確認は `pr-only` の場合だけの追加と明記された。`local-update` の手順は変わらず、1 節と AC 6 に反しない。
  - 確認するのは PR / MR 一覧とブランチ名で、重なりそうなものだけ内容を見る。全件の調査を求めないことも書かれ、`04.process-definition.md` 2.2 節と `04.branching.md` 6.1 節に合う。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：スキルと文書への反映は実装後に確認する。Windows 11 では確認していない。
