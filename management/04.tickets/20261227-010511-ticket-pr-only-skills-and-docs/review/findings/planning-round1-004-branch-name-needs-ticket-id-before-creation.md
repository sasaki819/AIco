---
id: planning-round1-004-branch-name-needs-ticket-id-before-creation
title: 1 PR 完結では、標準の命名例 `feature/<チケットID>` で作業ブランチを先に作れない
status: done
created: 2026-12-27 12:15:05
updated: 2026-12-27 15:18:43
severity: major
reviewer: worker-high
---

# 1 PR 完結では、標準の命名例 `feature/<チケットID>` で作業ブランチを先に作れない

## 対象

- `management/04.tickets/20261227-010511-ticket-pr-only-skills-and-docs/plan.md:31-38`（3 節の表）
- `template/.agents/skills/aico-create-ticket/SKILL.md:16,24`
- `docs/04.user-guide/01.getting-started.md:70`
- `docs/03.spec/04.branching.md:67-68`
- 比較基点：`2d5abaa (+uncommitted)`

## 指摘内容と根拠

- 計画は、作業ブランチを先に作り、起票時の `--branch` に現在のブランチ名を指定するとしている。
- チケット ID には起票時の日時が入り、起票するまで決まらない。そのため、AIco が標準の例として示す `feature/<チケットID>` の名前では、ブランチを先に作れない。この命名を規約にしている導入先では、既定の 1 PR 完結が手順どおりに進まない。
- 模擬リポジトリで確かめた結果は次のとおり。
  - 統合ブランチでは `--dry-run` も拒否され、ID を先に調べられない。
  - 別のブランチで `--dry-run` を実行しても、返る ID は実際の起票時と異なる（秒が進むため）。
  - 仮の名前のブランチで `--branch` を省略して起票し、`git branch -m <返された branch>` で改名すると、`ticket_status.py` がチケットを特定し、`aico-ticket-start` を推奨する。
- `04.branching.md` 3.2 節は、チケットの `branch` を現在のブランチ名へ合わせる方法だけを示す。この方法では、導入先の命名規約に合わない名前が残る。
- `aico-ticket-start` は、導入先に Git worktree の方針があれば従うと定めている（`SKILL.md:25`）。ブランチの作成を `aico-create-ticket` へ移す計画には、この扱いも書かれていない。

### 推奨する直し方

- 3 節に、名前にチケット ID を含む場合の手順（仮の名前で作成、`--branch` を省略して起票、返された名前へ改名）を加える。
- `aico-create-ticket` がブランチを作る場合も、導入先の worktree 方針に従うことを書く。
- `04.branching.md` 3.2 節・新しいガイドページ・手順の検査にも反映する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：推奨のとおり、名前にチケット ID を含む場合は、仮の名前で作成し、起票後に改名する。導入先の worktree 方針に従うことも書く。

## 修正内容

- **修正概要**：`plan.md` 3 節に、仮の名前で作業ブランチを作り、起票後に改名する手順と、導入先の worktree 方針に従うことを加えた。6 節の `04.branching.md`、7 節の新しいページ、手順の検査、独立ワーカーの確認にも反映した。
- **検証**：模擬リポジトリ（Linux・Python 3.14.4）で、手順が現在のスクリプトのまま成り立つことを確認した（`notes/001-pr-only-flow-check.md`）。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `plan.md` 3 節に、仮の名前で作成し、`--branch` を省略して起票し、返された名前へ改名する手順がある。別の規約名の場合に `branch` を更新することと、worktree の方針に従うことも書かれている。6 節・7 節・検証方針にも反映されている。
  - 模擬リポジトリで、改名後にチケットが特定され、完了と統合まで進められた。worktree の中での改名と、別の規約名への変更でも特定できた。
  - worktree の扱いは導入先の方針に従うだけで、`04.branching.md` 6.2 節と `05.branching.md` 5 章に反しない。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：実際の GitHub / GitLab での PR / MR 操作（squash マージで模擬）と Windows 11 での動作。
