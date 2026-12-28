---
id: closing-round5-001-refresh-command-not-covered-by-doc-tests
title: ガイドと仕様書の最新化のコマンドを変えても、文書の検査で気づけない
status: done
created: 2026-12-28 12:50:53
updated: 2026-12-28 14:01:33
severity: minor
reviewer: worker-high
---

# ガイドと仕様書の最新化のコマンドを変えても、文書の検査で気づけない

## 対象

- `tests/test_user_guide.py` の `SHARED_RULES`
- 検査されていない記述：
  - `docs/03.spec/04.branching.md` 3 章の「統合ブランチ上」「ほかのブランチ上」の項目
  - `docs/04.user-guide/04.user-guide.md` 5 章「統合ブランチの最新化」
  - `docs/04.user-guide/06.pr-only-workflow.md` 2 章「ブランチは最新の統合ブランチから作り、短い期間で統合する」
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- 最新化のコマンドを検査しているのは、`template/AGENTS.md` だけである（`test_template_agents_md_describes_both_policies`）。仕様書とガイドのコマンドを変えても、テストは通過する。
- closing-round4-001 は、ガイド 5 章のコマンドが `git pull --no-rebase` だったために起きた。修正で、失敗した場合の進め方は照合表に加わったが、コマンドそのものは入っていない。そのため、ガイド 5 章のコマンドだけを元に戻しても気づけない。
- リポジトリの写しで 1 か所ずつ書き換え（ガイドは写しも同じ内容にする）、`tests.test_user_guide` を実行した。次の 6 通りは、すべて通過した。

  | 文書 | 書き換え |
  | :--- | :--- |
  | `04.user-guide.md` 5 章 | `git pull --ff-only` を `git pull --no-rebase` に変える |
  | `04.user-guide.md` 5 章 | `git pull --ff-only` を `git pull` に変える |
  | `06.pr-only-workflow.md` 2 章 | コマンド例の `git pull --ff-only` を `git pull --no-rebase` に変える |
  | `06.pr-only-workflow.md` 2 章 | `git fetch origin main:main` を `git fetch origin` に変える |
  | `04.branching.md` 3 章 | 「統合ブランチ上」の `git pull --ff-only` を `git pull --no-rebase` に変える |
  | `04.branching.md` 3 章 | 「ほかのブランチ上」の `git fetch origin <統合ブランチ>:<統合ブランチ>` を `git fetch origin` に変える |

- `git pull --no-rebase` にすると、PR 型の統合ブランチにマージコミットができる（closing-round4-001）。`git fetch origin` にすると、ローカルの統合ブランチが古いまま残り、別の作業のファイルが変更ファイルに載る（closing-round2-004）。
- **重要度を `minor` とした理由**：現在の文書に誤りはなく、今後の書き換えを見逃すおそれだけである。

### 推奨する直し方

- `SHARED_RULES` に、「ローカルの統合ブランチを最新にするコマンドは、分岐していれば止まるものを使う（両方の統合ポリシー）」という決まりを 1 件加える。箇所と要となる語は、次の 6 か所とする。

  | 文書 | 要となる語 |
  | :--- | :--- |
  | `AGENTS.md` 1 節 | ``統合ブランチ上では `git pull --ff-only`、ほかのブランチ上では `git fetch origin <統合ブランチ>:<統合ブランチ>` `` |
  | `04.branching.md` 3 章 | ``^- \*\*統合ブランチ上\*\*：`git pull --ff-only` を実行する`` |
  | `04.branching.md` 3 章 | ``^- \*\*ほかのブランチ上\*\*：`git fetch origin <統合ブランチ>:<統合ブランチ>` を実行する`` |
  | `04.user-guide.md` 5 章 | ``統合ブランチへ切り替え、`git pull --ff-only` を実行します`` |
  | `06.pr-only-workflow.md` 2 章 | `^git pull --ff-only$` |
  | `06.pr-only-workflow.md` 2 章 | `` `git fetch origin main:main` を使います`` |

- 写しにこの決まりを加えて試すと、上の 6 通りをすべて検出し、現在の文書は通過した。
- closing-round4-002 で対象外とした、worktree の説明にあるコマンドは、引き続き対象にしなくてよい。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-28、人間が承認）
- **理由・方針**：
  - 現在の文書に誤りはないが、closing-round4-001 と同じ誤りが、気づかれずに戻るおそれがあるためである。
  - 推奨する直し方の照合表への追加に代えて、どの文書でも、最新化のコマンドが分岐していれば止まる形だけであることを検査する。対象の 6 か所に限らず、ほかのコマンド例の書き換えも検出できるためである。
  - 再確認で伝えられた気づき 4 点も、あわせて直す（人間が承認）。
    - `04.user-guide.md` 5 章（PR 型）：直接のコミットの確かめ方を、`git pull` に失敗した場合に限らない書き方にする。
    - `06.pr-only-workflow.md` 2 章：`git pull` の失敗の原因を、直接のコミットだけとする書き方を改める。
    - `04.user-guide.md` 5 章（直接コミット型）：rebase の後に作業ブランチをそのままにした場合の結果に、変更ファイルが誤ることを加える。
    - `06.pr-only-workflow.md` 9 章と `04.branching.md` 4.1 節：PR 型へ切り替える前に、統合ブランチの未 push のコミットを push することを加える。

## 修正内容

- **`tests/test_user_guide.py`**：`test_integration_branch_is_updated_only_by_commands_that_stop_on_divergence` を加えた。規約・スキル・テンプレート・方針・仕様書・ガイド・`README.md` のすべてで、次の形だけを使っていることを確かめる。CI で統合ブランチの参照だけを取得する説明（`refs/remotes/` を含む行）は、目的が違うため対象にしない。
  - `git pull` は `--ff-only` を付ける。
  - `git fetch origin` は `<統合ブランチ>:<統合ブランチ>` を付ける。
- **あわせて直した 4 点**：ガイドは `template/management/01.manual/` の写しも同じ内容にした。
  - `04.user-guide.md` 5 章（PR 型）：`git pull --ff-only` の後に、成功したかどうかにかかわらず `git log origin/main..main` で直接のコミットを確かめる書き方にした。
  - `06.pr-only-workflow.md` 2 章：最新にした後に `git log origin/main..main` で確かめる手順とし、`git pull --ff-only` が失敗する原因は「多くはこのコミット」とした。
  - `04.user-guide.md` 5 章（直接コミット型）：rebase の後に作業ブランチをそのままにすると、変更ファイルに別の作業のファイルが載ることを加えた。
  - `06.pr-only-workflow.md` 9 章と `04.branching.md` 4.1 節：PR 型へ切り替える前に、未 push のコミットを push することを加えた。照合表にも、この決まり（2 か所）を加えた。
- **確認**：
  - 指摘にある 6 通りに、ほかの章のコマンド例などの 8 通りを加えた 14 通りの書き換えを、すべて検出した。
  - 模擬リポジトリで、未 push のコミットを残したまま PR 型へ切り替えると、切替の PR に混ざり、squash で統合した後の `git pull --ff-only` が失敗することを確かめた。先に push すれば、どちらも起きない。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **判定**：解消（2026-12-28）。指摘にある 6 通りの書き換えは、すべて検出できる。あわせて直した 4 点も、記載どおりに直っている。テストが見逃す別の形が見つかったため、新しい指摘 [closing-round6-001](closing-round6-001-refresh-check-misses-plain-and-forced-fetch.md) とした。
- **テストの確認**：リポジトリの写しで 1 か所ずつ書き換え、`tests.test_user_guide` を実行した。

  | 書き換え | 試した数 | 検出した数 |
  | :--- | :--- | :--- |
  | `git pull`・`git fetch origin` の誤った形（指摘の 6 通りを含む） | 15 | 15 |
  | `git fetch` だけの形、強制する形、別のコマンドへの置き換え、行の削除 | 11 | 1（残りは新しい指摘とした） |
  | 切替前の push と、直接のコミットの確かめ方を、逆の内容にするか消す | 7 | 7 |

  - 正しい言い換えは 9 通りを試し、5 通りが通過した。失敗した 4 通りは、`git pull origin main --ff-only`、`git pull -q --ff-only`、説明文で単に `git pull` と書いた場合、使わないコマンドの例として `git pull --no-rebase` を挙げた場合である。書き方を揃えれば避けられるため、指摘にはしない。
- **PR 型への切替の確認**：模擬リポジトリで、9 章と 4.1 節の手順を `tools/aico init --integration-policy pr-only` から PR の統合後の `git pull --ff-only` まで行った。統合は、squash と merge の両方で試した。

  | 未 push のコミット | リモート | 進め方 | 結果 |
  | :--- | :--- | :--- | :--- |
  | なし | 進んでいない・進んでいる | そのまま切り替える | PR には切替の 6 ファイルだけが載る |
  | あり | 進んでいない | 先に push する | 同上 |
  | あり | 進んでいる | push と `git pull --ff-only` が失敗し、merge か rebase で取り込んでから push する | 同上 |
  | あり | 進んでいない・進んでいる | push せずに切り替える | 未 push のコミットが PR に混ざる。squash の場合は、統合後の `git pull --ff-only` も失敗する |

- **最新化の確認**：
  - `pr-only`：直接のコミットがあれば、リモートが進んでいなくても `git log origin/main..main` に表示され、`git pull --ff-only` が失敗した後でも表示された。直接のコミットがなく、コミットしていない変更が原因で `git pull --ff-only` が失敗した場合は、何も表示されなかった。「多くはこのコミット」という書き方と合う。
  - `local-update`：分岐した統合ブランチを rebase で取り込み、作業ブランチをそのままにすると、別の作業のファイルが変更ファイルに載り、統合時に競合した。merge の場合と、作業ブランチも rebase した場合は、どちらも起きなかった。
- **文書の照合**：直した箇所は、`template/AGENTS.md` 1 節、`04.branching.md` 3 章、もう一方の統合ポリシーの記述、`plan.md`（6 節・検証方針・ステップ・判断ログ）と食い違わない。ガイド 2 ページは、`template/management/01.manual/` の写しと一致している。
- **実行環境**：Linux 7.0.0-48-generic、Git 2.53.0、Python 3.14.4（記録のスクリプトは `uv run` による）。修正の担当とは別のワーカー（`worker-high`）が確認した。
- **未確認事項**：Windows での実行、全自動テスト（`tests.test_user_guide` だけを実行）、実際の Git サーバーでの PR / MR の統合（ローカルの bare リポジトリで代用）
