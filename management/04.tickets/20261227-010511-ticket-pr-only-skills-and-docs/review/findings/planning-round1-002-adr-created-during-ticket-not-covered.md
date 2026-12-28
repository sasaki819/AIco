---
id: planning-round1-002-adr-created-during-ticket-not-covered
title: チケットの作業中に生じた ADR を `pr-only` で記録する手順がない
status: done
created: 2026-12-27 12:15:05
updated: 2026-12-27 15:18:43
severity: major
reviewer: worker-high
---

# チケットの作業中に生じた ADR を `pr-only` で記録する手順がない

## 対象

- `management/04.tickets/20261227-010511-ticket-pr-only-skills-and-docs/plan.md:40-42,74`（3 節・5 節の `aico-create-adr`）
- `docs/03.spec/03.workflow.md:79`
- `template/.agents/skills/aico-create-adr/SKILL.md:20,27`
- `template/.agents/skills/aico-ticket-design/SKILL.md` 手順 2
- 比較基点：`2d5abaa (+uncommitted)`

## 指摘内容と根拠

- 計画の「未マージの記録を参照する場合」は、起票するときの参照だけを扱う。設計中に重要な判断が生じ、ADR を作る場面の手順がない。
- `docs/03.spec/03.workflow.md:79` は、フェーズに関わらず ADR を作り、チケットと紐づけるよう求めている。1 PR 完結では、このときチケットは必ず未マージである。
- 模擬リポジトリで確かめた結果は次のとおり。
  - 管理用ブランチで `create_adr.py --ticket <未マージのチケット>` を実行すると、`対象記録が見つかりません` で失敗する（終了コード 1）。
  - ADR が未マージのまま、作業ブランチで `--add adrs=<ADR_ID>` を実行しても同じエラーになる。本文にリンクを書くと、`doctor.py` が `リンク先が存在しません` の `ERROR` を出す。
  - ADR をマージしただけでも失敗する。作業ブランチへ統合ブランチを取り込むと成功する。
- `aico-ticket-close` は、完了前に ADR へのリンクを DoD に書くよう求めている。手順がないと、利用者は完了の直前でつまずく。

### 推奨する直し方

- 次の順序を `aico-create-adr`・`04.branching.md` 3.2 節・新しいガイドページに加える。
  1. 管理用ブランチで、`--ticket` を付けずに ADR を作る。
  2. PR / MR で先にマージする。
  3. 作業ブランチへ統合ブランチを取り込む。
  4. チケット側に `--add adrs=<ADR_ID>` と本文のリンクを記録する。
- 作業ブランチで ADR を作る形を認める場合は、`04.branching.md` 2.2 節の禁止事項の変更になるため、人間の判断を得る（スクリプト上は成功する）。
- 手順の検査にも、この流れを加える。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：作業中に生じた ADR は、チケットと同じ作業ブランチで作り、同じ PR / MR に含める（作業ブランチの更新範囲の例外とする）。  
  チケットが統合されるまで他の人が参照できないため、早く共有したい ADR だけは、管理用ブランチで作って先にマージする。

## 修正内容

- **修正概要**：`plan.md` 4.1 節に、作業中に生じた ADR を同じ作業ブランチで作る手順と、管理用ブランチで先にマージする場合の手順を加えた。5 節の `aico-create-adr`、7 節の新しいページ、手順の検査、独立ワーカーの確認にも反映した。
- **検証**：模擬リポジトリ（Linux・Python 3.14.4）で、手順が現在のスクリプトのまま成り立つことを確認した（`notes/001-pr-only-flow-check.md`）。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `plan.md` 4.1 節に、同じ作業ブランチで作る手順と、管理用ブランチで先にマージする手順の両方がある。5 節の `aico-create-adr`、7 節の新しいページ、検証方針にも反映されている。
  - 模擬リポジトリで、作業中の ADR を `--ticket` 付きで作成し、同じ PR で統合できた。既存の ADR は変わらなかった。
  - 既存の ADR を置き換える場合も、先にマージして作業ブランチへ取り込めば `adrs` に記録できた。取り込む前と、未マージのチケットを `--ticket` に指定した場合は、計画の説明どおりエラーになった。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：実際の GitHub / GitLab での PR / MR 操作（squash マージで模擬）と Windows 11 での動作。
