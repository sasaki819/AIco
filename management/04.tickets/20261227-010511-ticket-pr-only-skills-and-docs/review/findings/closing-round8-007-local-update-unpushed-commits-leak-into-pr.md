---
id: closing-round8-007-local-update-unpushed-commits-leak-into-pr
title: "`local-update` で作業ブランチを PR / MR で統合すると、統合ブランチの未 push のコミットが混ざる"
status: done
created: 2026-12-28 18:44:37
updated: 2026-12-29 02:02:13
severity: minor
reviewer: worker-high
---

# `local-update` で作業ブランチを PR / MR で統合すると、統合ブランチの未 push のコミットが混ざる

## 対象

- `template/AGENTS.md` 1 節「統合ブランチの最新化」と、`docs/03.spec/04.branching.md` 3 章
- `docs/04.user-guide/04.user-guide.md` 5 章と、その写し
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- **種類**：手順どおりに進めて、誤りが起きるもの。コミットは失われない。
- 本チケットで、未 push のコミットがあっても、リモートだけにあるコミットがなければ「そのまま進める」と明記した。ローカルで統合する場合は正しいが、PR / MR で統合する場合に必要な push が書かれていない。
- 未 push の別の作業と起票を残したまま、作業ブランチを PR / MR で統合すると、別の作業のファイルが入った。「変更ファイル」には載らない。
- squash で統合した後は、`git pull --ff-only` が失敗し、`git merge origin/main` でもチケットの記録が競合した。先に push しておくと、どちらも起きなかった。
- 指摘したワーカーとは別に、親セッションも、ローカルの bare リポジトリで再現した。

### 推奨する直し方

- PR / MR を出す前に、統合ブランチを push することを加える。

## 採否判断（人間選別）

- **判断**：採用（2026-12-28、人間）
- **理由**：今回加えた手順に従うと誤りが起きるため、本チケットで直す。
- **決めたこと**：`local-update` の手順に加わるため、AC 6 の例外に加える（AC の変更も承認）。

## 修正内容

- **作業ブランチを PR / MR で統合する前に、統合ブランチを push すること**（`local-update`）を、次の箇所に書いた。
  - `template/AGENTS.md` 1 節の「統合ブランチの最新化」
  - `04.branching.md` 3 章
  - `04.user-guide.md` 5 章（`template/management/01.manual/` の写しも同じ内容）
- **`index.md` の AC 6 と、`plan.md` 1 節**：`local-update` の例外に加えた。
- **テスト**
  - 3 か所を照合表に加えた（`tests/test_user_guide.py`）。
  - `test_local_update_push_before_pull_request_keeps_other_work_out` を加えた（`tests/test_daily_scripts.py`）。先に push すれば、別の作業が PR に入らず、squash で統合した後も `git pull --ff-only` が成功することを確かめる。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **判定**：解消（2026-12-29）。
- **確かめ方**：未 push の別の作業と起票がある `local-update` の模擬リポジトリで、作業ブランチを PR で統合した。リモートが進んでいない場合、進んでいて merge で取り込む場合、rebase で取り込む場合のそれぞれを、3 つの統合方法で実行した（9 通り）。
- **結果**：push する前は、すべてで `src/local.txt` が PR に入っていた。push した後は、すべてで自分のファイルだけになった。統合した後の `git pull --ff-only` も成功し、競合は起きなかった。
- **検査の確認**：3 つの文書で push の時期を逆にするか不要とする書き換えと、テストの手順から push を除く変更は、どちらも検出した。
- **実行環境**：Linux 7.0.0-48-generic、Git 2.53.0、Python 3.14.4、uv 0.13.8。修正の担当とは別のワーカー（`worker-high`）が確認した。
- **未確認事項**：Windows での実行、実際の GitHub / GitLab での操作（ローカルの bare リポジトリで代用）、全自動テスト（`tests.test_user_guide` と、今回の差分で変わったテストだけを実行し、通過した）。
