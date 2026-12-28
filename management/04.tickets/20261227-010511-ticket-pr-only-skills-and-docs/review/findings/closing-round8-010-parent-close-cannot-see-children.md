---
id: closing-round8-010-parent-close-cannot-see-children
title: "`pr-only` で親チケットを完了するとき、子の有無と結果がわからない"
status: done
created: 2026-12-28 18:44:37
updated: 2026-12-29 02:02:13
severity: minor
reviewer: worker-high
---

# `pr-only` で親チケットを完了するとき、子の有無と結果がわからない

## 対象

- `template/.agents/skills/aico-ticket-close/SKILL.md` 1 節の手順 3 と、`docs/03.spec/06.skills.md` の `aico-ticket-close`
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- **種類**：手順どおりに進めて、誤りが起きるもの。コミットは失われない。
- `pr-only` では、親の `children` に子が記録されず、`ticket_status.py` にも表示されない。子が未着手のまま親を完了しても、`doctor.py` の `ERROR` は 0 件だった。
- 子を先に完了して統合しても、親の作業ブランチで見える子の記録は `open` のままだった。統合ブランチを取り込むと `done` になった。
- 指摘したワーカーとは別に、親セッションも、ローカルの bare リポジトリで再現した。

### 推奨する直し方

- 最新の統合ブランチを取り込んでから、`parent` に本チケットの ID を持つチケットを探すことを加える。

## 採否判断（人間選別）

- **判断**：採用（2026-12-28、人間）
- **理由**：今回加えた手順に従うと誤りが起きるため、本チケットで直す。

## 修正内容

- **`aico-ticket-close` 1 節の手順 3 と、`06.skills.md`**：`pr-only` では、子の有無と結果を、最新の統合ブランチで、`parent` に本チケットの ID を持つ記録を探して確かめることを加えた。スキルには、切り替えずに探すコマンド（`git grep`）も書いた。
- **推奨する直し方から変えた点**：統合ブランチの取り込みは求めない。取り込むには先にコミットが必要だが、完了の手順は事前のコミットを求めていないためである。
- **テスト**
  - 照合表に 1 件を加えた（`tests/test_user_guide.py`）。
  - `test_pr_only_parent_finds_children_on_integration_branch` を加えた（`tests/test_daily_scripts.py`）。作業ブランチにある子の記録が古くても、書いたコマンドで統合ブランチの記録が見つかることを確かめる。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **判定**：解消（2026-12-29）。
- **確かめ方と結果**：親と子 3 件を先に統合し、子 1 件を完了・統合した後に、統合前の古い親の作業ブランチで確かめた。
  - `children` は空で、`ticket_status.py` の出力にも子は現れなかった。
  - 書かれた `git grep` を実行すると、子 3 件がすべて見つかった。結果は統合ブランチの記録（`status: done`）で確かめられた。
  - 統合ブランチと同じ名前のファイルやフォルダがあると、`git grep` は曖昧な指定としてエラーで止まる。見落としにはならず、末尾に `--` を付ければ進める。
- **検査の確認**：探す場所を作業ブランチに変える書き換えは、文書の検査とテストの両方が検出した。
- **新しい指摘**：親チケットを中止する場合にも同じ問題が残るため、[closing-round9-001](closing-round9-001-parent-cancel-cannot-see-children.md) に記録した。本指摘の修正には影響しない。
- **実行環境**：Linux 7.0.0-48-generic、Git 2.53.0、Python 3.14.4、uv 0.13.8。修正の担当とは別のワーカー（`worker-high`）が確認した。
- **未確認事項**：Windows での実行、実際の GitHub / GitLab での操作（ローカルの bare リポジトリで代用）、全自動テスト（`tests.test_user_guide` と、今回の差分で変わったテストだけを実行し、通過した）。
