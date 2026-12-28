---
id: planning-round1-001-followup-ticket-violates-branch-responsibility
title: 同じ作業ブランチで後続チケットを起票する手順が、作業ブランチの更新範囲の規定と矛盾する
status: done
created: 2026-12-27 12:15:05
updated: 2026-12-27 15:18:43
severity: major
reviewer: worker-high
---

# 同じ作業ブランチで後続チケットを起票する手順が、作業ブランチの更新範囲の規定と矛盾する

## 対象

- `management/04.tickets/20261227-010511-ticket-pr-only-skills-and-docs/plan.md:42,54-58,82,84`（3 節・4 節・6 節）
- `docs/02.policy/05.branching.md:77`（計画の対象外）
- `docs/03.spec/04.branching.md:44`（計画の対象は 3.2 節だけ）
- 比較基点：`2d5abaa (+uncommitted)`

## 指摘内容と根拠

- 計画は、区切って閉じるときの後続チケットを、先行チケットの作業ブランチで起票するとしている。
- 一方、`docs/03.spec/04.branching.md` 2.2 節と `docs/02.policy/05.branching.md` 3.1 節の `pr-only` の表は、作業ブランチで更新してはならないものに「他チケットの記録」を挙げている。例外は、Runbook 実施記録の `followups` への追記だけである。
- 計画が直すのは `04.branching.md` の 3.2 節だけで、2.2 節の表と `05.branching.md` は対象に入っていない。このまま進めると、スキルの手順が仕様書とポリシーの禁止事項に反したまま残る。
- 置換後の `AGENTS.md` にも「起票のみの先行マージは管理用ブランチ」とあり、後続チケットを作業ブランチで起票してよいことは読み取れない。

### 推奨する直し方

- `04.branching.md` 2.2 節の表に、「区切って閉じるときの後続チケットの起票」を例外として加える。
- `docs/02.policy/05.branching.md` 3.1 節を計画の対象に加え、同じ例外を書く。AC 4 の対象文書にも加えるかを人間に確認する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：作業中のチケットから生じた後続チケットの起票を、作業ブランチの更新範囲の例外として認める。  
  `docs/02.policy/05.branching.md` 3.1 節も計画に加え、AC 4 の対象文書にも加える。

## 修正内容

- **修正概要**：`plan.md` 4.1 節に、作業中に生じた後続チケットと ADR の新規作成を、作業ブランチの更新範囲の例外とすることを書いた。6 節で、`04.branching.md` 2.2 節と `05.branching.md` 3.1 節の両方に同じ例外を加えることにした。2 節の `AGENTS.md` の置換文案と、`index.md` の AC 4 にも反映した。
- **検証**：模擬リポジトリ（Linux・Python 3.14.4）で、手順が現在のスクリプトのまま成り立つことを確認した（`notes/001-pr-only-flow-check.md`）。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `plan.md` 2 節の `AGENTS.md` 文案、4.1 節、6 節（`04.branching.md` 2.2 節と `05.branching.md` 3.1 節の両方）、`index.md` の AC 4 に、同じ例外が書かれている。両文書の現在の禁止事項と照合し、残る矛盾はなかった。
  - 既存記録を書き換えない条件も明記され、ADR `20261223-050356-adr-pr-only-workflow-and-dashboard-policy` の片方向参照の決定と矛盾しない。
  - 模擬リポジトリで、作業ブランチに後続チケットを作って同じ PR にまとめた。統合後も診断エラーはなく、一覧 5 ファイルは変わらず、後続チケットが着手の候補に出た。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：実際の GitHub / GitLab での PR / MR 操作（squash マージで模擬）と Windows 11 での動作。
