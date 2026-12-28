---
id: closing-round6-001-refresh-check-misses-plain-and-forced-fetch
title: 最新化のコマンドの検査が、`git fetch` だけの形や強制する形への書き換えを見逃す
status: done
created: 2026-12-28 14:01:07
updated: 2026-12-28 14:57:45
severity: minor
reviewer: worker-high
---

# 最新化のコマンドの検査が、`git fetch` だけの形や強制する形への書き換えを見逃す

## 対象

- `tests/test_user_guide.py` の `test_integration_branch_is_updated_only_by_commands_that_stop_on_divergence`
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- **種類**：テストが決まりの変更を見逃すもの。現在の文書に誤りはない。
- このテストが調べるのは、`git pull` と `git fetch origin` で始まるコマンドだけである。`git fetch` だけの形、`git fetch --force origin …`、`git merge`、`git reset --hard` は調べない。また、正しいコマンドの後ろに `--force` を付けた形も通過する。
- リポジトリの写しで 1 か所ずつ書き換え（ガイドは写しも同じ内容にする）、`tests.test_user_guide` を実行した。次の 10 通りは、すべて通過した。

  | 文書 | 元のコマンド | 書き換え |
  | :--- | :--- | :--- |
  | `06.pr-only-workflow.md` 2 章 | `git fetch origin main:main` | `git fetch` |
  | `04.branching.md` 3 章 | `git fetch origin <統合ブランチ>:<統合ブランチ>` | `git fetch` |
  | `06.pr-only-workflow.md` 2 章 | `git fetch origin main:main` | `git fetch --force origin main:main` |
  | `06.pr-only-workflow.md` 2 章 | `git fetch origin main:main` | `git fetch origin main:main --force` |
  | `06.pr-only-workflow.md` 2 章 | `git pull --ff-only` | `git fetch` と `git merge origin/main` の 2 行 |
  | `04.user-guide.md` 5 章 | `git pull --ff-only` | `git merge origin/main` |
  | `04.branching.md` 3 章 | `git pull --ff-only` | `git merge origin/<統合ブランチ>` |
  | `06.pr-only-workflow.md` 2 章 | `git pull --ff-only` | `git reset --hard origin/main` |
  | `06.pr-only-workflow.md` 2 章 | `git pull --ff-only` | 行を削除 |
  | `06.pr-only-workflow.md` 9 章 | `git pull --ff-only` | 行を削除 |

- 模擬リポジトリで、手元に未 push のコミットがあり、リモートも進んでいる状態を作り、`git fetch` の 2 つの形を実行した。
  - `git fetch`：成功するが、手元の統合ブランチは古いままである。別の作業のファイルが変更ファイルに載る原因になる（closing-round2-004）。
  - `git fetch --force origin main:main`：成功し、未 push のコミットが統合ブランチから外れる。
- **重要度を `minor` とした理由**：今後の書き換えを見逃すおそれだけである。`template/AGENTS.md` を `git fetch` に変えた場合は、`test_template_agents_md_describes_both_policies` が検出する。

### 推奨する直し方

- 検査の対象を `git fetch origin` から `git fetch` に広げ、`--force`・`-f` が付いた形を認めない。
- `docs/03.spec/08.adoption-and-migration.md` 208 行の「`git fetch` 時のタグ上書き衝突」は、最新化のコマンドではないため、対象から除く。
- 写しでこの直し方を試すと、現在の文書は通過し、上の 10 通りのうち `git fetch` を含む 5 通りを検出した。
- 残りの 5 通り（`git merge`・`git reset --hard` への置き換えと、行の削除）は、この直し方では検出できない。`git merge origin/main` は、直接コミット型で分岐した場合の正しい手順でもあり、コマンドの形だけでは区別できないためである。検出するには、照合表へ箇所を加える必要があるが、`plan.md` の判断ログで採らないとした方法である。

## 採否判断（人間選別）

- **判断**：採用（2026-12-28、人間）
- **理由**：テストの見逃しだけの指摘は直さずに採否を決める方針だったが、未検証の項目（squash 以外での統合、レビューの委譲、最後に直した文面）を確かめてから完了にすることになった。確認に時間を使うため、先に直して、最終の内容で一度に確かめる。
- **あわせて加える点**：統合ブランチがすでに保護されていて、未 push のコミットを push できない場合に、`pr-only` へ切り替える手順（再確認で伝えられた気づき）

## 修正内容

- **`tests/test_user_guide.py`**：`test_integration_branch_is_updated_only_by_commands_that_stop_on_divergence` の対象を、`git fetch origin` で始まる形から、すべての `git fetch` と `git reset --hard` へ広げた。`--force`・`-f` を付けた形も認めない。`08.adoption-and-migration.md` にあるタグの衝突の説明は、最新化のコマンドではないため、対象から除いた。
- **検出できるようになった書き換え**：指摘の 10 通りのうち 6 通り（`git fetch` を含む 5 通りと、`git reset --hard`）
- **検出しないままとした書き換え**：残りの 4 通り（`git merge` への置き換え 2 通りと、行の削除 2 通り）。指摘の「推奨する直し方」にあるとおり、検出には照合表への追加が必要で、`plan.md` の判断ログで採らないとした方法のためである。
- **あわせて加えた手順**：統合ブランチがすでに保護されていて、未 push のコミットを push できない場合に、`pr-only` へ切り替える手順を加えた。
  - 場所は、`06.pr-only-workflow.md` 9 章（`template/management/01.manual/` の写しも同じ内容）と `04.branching.md` 4.1 節である。
  - `tests/test_daily_scripts.py` に `test_switch_to_pr_only_when_unpushed_commits_cannot_be_pushed` を加え、merge・squash・rebase の 3 つの統合方法で、起票が切替に混ざらず、作業中のブランチも続けられることを確かめる。
- **確認**：
  - 誤った内容への書き換えは、これまでに検出できていたものをすべて検出した。正しい言い換え 49 通りは、どれも通過した。
  - 模擬リポジトリで、9 章のコマンドを文面から取り出して実行した。統合方法、リモートの進み、作業ブランチの push の有無を変えた 12 通りで、作業の統合まで進み、変更ファイルも正しかった。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **判定**：解消（2026-12-28）。修正内容にある 6 通りの書き換えは、すべて検出できる。検出しないままとした 4 通りは、記載どおり通過する。あわせて加えた切替手順は、文面どおりに進めても誤り・損失・行き止まりが起きない。
- **新しい指摘**：切替手順の検査に見逃しがあるため、次の 2 件とした。どちらもテストの見逃しで、手順の文面に誤りはない。
  - [closing-round7-001](closing-round7-001-switch-test-misses-mixing-and-plain-rebase.md)
  - [closing-round7-002](closing-round7-002-protected-switch-steps-not-covered-by-doc-tests.md)
- **検査の確認**：リポジトリの写しで 1 か所ずつ書き換え、`tests.test_user_guide` を実行した。
  - 指摘以外の誤った形も 15 通りを試し、すべて検出した（`-f`、`+main:main`、`--all`、別のブランチへの取得、`--rebase`、`--ff` など）。
  - `git pull --ff-only` を `git switch -C main origin/main` や `git reset --keep origin/main` に変えた場合と、同じ行の後ろに `|| git reset --hard origin/main` を足した場合は通過する。起こりにくい書き換えのため、指摘にはしない。
- **切替手順の確認**：9 章のコマンドを文面から取り出し、統合ブランチへの直接の push を拒否する bare リポジトリに対して実行した。切替の後、作業ブランチの完了と統合まで進めた。

  | 条件 | 統合方法 | 結果 |
  | :--- | :--- | :--- |
  | 基本（未 push のコミットが 2 件で、作業ブランチは 1 件目から作成） | merge・squash・rebase | 正常 |
  | 作業ブランチが push 済みで、リモートも進んでいる | merge・squash・rebase | 正常 |
  | 作業ブランチが、2 件目も取り込み済み | merge・squash・rebase | 正常 |
  | 上の 2 つの組み合わせ | squash | 正常 |
  | 未 push のコミットに、完了したチケットのローカルマージを含む | merge・squash | 正常 |
  | `docs/unpushed` に、PR 上で修正が加わった | squash | 正常 |
  | `docs/unpushed` に、進んだ統合ブランチを取り込んだ | squash | 正常 |
  | 付け替えを、切替の統合後に行った | merge・squash・rebase | 正常 |
  | 付け替えずに、統合ブランチを取り込んだ | squash・rebase | チケットの記録と一覧が競合する（文面の説明どおり） |

  - 「正常」は、切替の PR が 6 ファイルだけで起票を含まず、変更ファイルが自分の成果物だけになり、`doctor --strict` が通り、失われたファイルがないことを指す。
- **文書の照合**：ガイド全ページは、`template/management/01.manual/` の写しと一致する。9 章、`04.branching.md` 3 章・4.1 節、`template/AGENTS.md` 1 節、ガイドのほかの章、`plan.md`（6 節・検証方針・判断ログ）の間に、食い違いはない。
- **実行環境**：Linux 7.0.0-48-generic、Git 2.53.0、Python 3.14.4、uv 0.13.8。修正の担当とは別のワーカー（`worker-high`）が確認した。
- **未確認事項**：Windows での実行、全自動テスト（`tests.test_user_guide` と追加した 1 件だけを実行し、どちらも通過）、実際の GitHub / GitLab での保護設定と PR / MR の統合
