---
id: closing-round4-001-guide-pull-merges-into-integration-branch-under-pr-only
title: ユーザーガイドの最新化のコマンドが、PR 型では統合ブランチにマージコミットを作る
status: done
created: 2026-12-28 11:20:00
updated: 2026-12-28 12:51:28
severity: minor
reviewer: worker-high
---

# ユーザーガイドの最新化のコマンドが、PR 型では統合ブランチにマージコミットを作る

## 対象

- `docs/04.user-guide/04.user-guide.md` 5 章「統合ブランチの最新化」（写し：`template/management/01.manual/04.user-guide.md`）
- 食い違う記述：`template/AGENTS.md` 1 節と `docs/03.spec/04.branching.md` 3 章の `pr-only` の項目、`docs/04.user-guide/06.pr-only-workflow.md` 2 章
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- ガイド 5 章の「統合ブランチの最新化」は、統合ポリシーを限定せずに `git pull --no-rebase` を案内している。同じ章の「PR 型（`pr-only`）の場合」の項目にも、最新化についての例外はない。文書どうしの照合でも、この箇所を両方の統合ポリシーに共通の決まりとして扱っている。
- `pr-only` では、統合ブランチに未 push のコミットがあれば、進めずに人間に確認する決まりである。`06.pr-only-workflow.md` 2 章のコマンドも `git pull --ff-only` で、分岐していれば止まる。
- 模擬リポジトリ（`pr-only`）で、統合ブランチへ誤って直接コミットし、リモートにも別のコミットがある状態から、それぞれのコマンドを実行した結果は次のとおりである。

  | コマンド | 結果 |
  | :--- | :--- |
  | `git pull --ff-only`（`AGENTS.md`・`06.pr-only-workflow.md`） | 終了コード 128 で止まり、分岐に気づける |
  | `git pull --no-rebase`（ガイド 5 章） | 終了コード 0 で、統合ブランチにマージコミットができる |

- 後者から作業ブランチを作って進めると、誤って直接コミットしたファイル（`src/direct.txt`）が別の PR の差分に入り、変更ファイルには載らなかった。`doctor.py --strict` も終了コード 0 だった。
- closing-round3-001 の修正で、`local-update` で分岐した場合に合わせたコマンドを、共通の項目に書いたことが原因である。
- **重要度を `minor` とした理由**：`pr-only` で、統合ブランチへ誤って直接コミットし、リモートとも分岐している場合に限られる。PR 型の利用者は、主に `06.pr-only-workflow.md` を参照する。AI が従う `AGENTS.md` とスキルは正しい。

### 推奨する直し方

- 共通のコマンドを `git pull --ff-only` に戻す。失敗した場合だけ、直接コミット型では `git pull --no-rebase` で取り込み、PR 型では進めずに、統合ブランチへの直接のコミットの扱いを決めるように書き分ける。
- `git pull --no-rebase` を検査している照合表の正規表現も、あわせて直す。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-28、人間が承認）
- **理由・方針**：
  - 導入先へ配るガイドの誤りで、案内どおりに進めると、誤って直接コミットしたファイルが別の PR に混ざるためである。
  - 共通のコマンドを `git pull --ff-only` に戻し、失敗した場合の進め方を統合ポリシー別に書く。
  - 再確認で伝えられた気づきのうち、同じ混入や競合につながる次の 2 点も、あわせて直す（人間が承認）。どちらも `template/AGENTS.md` の「統合ブランチの最新化」である。
    - `pr-only`：直接のコミットが残っていても、リモートが進んでいなければ `git pull --ff-only` は成功する。直接のコミットがないことを確かめるコマンドを加える。
    - `local-update`：merge を勧めているが、コマンドを書いていない。Git の設定（`pull.rebase=true`）によっては `git pull` が rebase になるため、`git merge origin/<統合ブランチ>` と書く。

## 修正内容

- **`docs/04.user-guide/04.user-guide.md` 5 章**：最新化のコマンドを、両方の統合ポリシーに共通の `git pull --ff-only` に戻した。失敗した場合の進め方は、次のように分けて書いた。
  - **直接コミット型**：`git merge origin/main` で取り込む。rebase で取り込む場合は、作業ブランチも統合ブランチの上へ rebase する。
  - **PR 型**：取り込まずに、統合ブランチへの直接のコミットの扱いを先に決める。
- **`docs/04.user-guide/06.pr-only-workflow.md` 2 章**：PR 型の利用者が主に読むページのため、直接のコミットの確かめ方と、そのまま進めないことを加えた。
- **写し**：`template/management/01.manual/` の 2 ページも、同じ内容にした。
- **あわせて直した 2 点**：`template/AGENTS.md` 1 節と、対応する `docs/03.spec/04.branching.md` 3 章を直した。
  - `pr-only`：最新化のコマンドが成功しても直接のコミットが残ることがあるため、`git log origin/<統合ブランチ>..<統合ブランチ>` でも確かめることを加えた。
  - `local-update`：`AGENTS.md` に、勧めるコマンド `git merge origin/<統合ブランチ>` を書いた（仕様書には以前から書いてある）。
- **確認**：
  - 模擬リポジトリで、直接のコミットの有無・リモートの進み・実行するブランチ・`pull.rebase` の設定を組み合わせた 16 通りを試した。最新化の後の `git log` は、直接のコミットがある場合だけ、そのコミットを表示した。
  - `test_pr_only_direct_commit_on_integration_branch_leaks_unlisted` に、最新化のコマンドが成功しても直接のコミットが残ることの確認を加えた。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **判定**：解消（2026-12-28）。ガイドのとおりに進めても、PR 型の統合ブランチにマージコミットはできず、直接のコミットがあれば、進める前に気づける。あわせて直した 2 点も正しい。文書の検査に残る見逃しは、新しい指摘 [closing-round5-001](closing-round5-001-refresh-command-not-covered-by-doc-tests.md) とした。
- **確認したこと**：`AGENTS.md` とスキルだけを読む AI と、ガイドだけを読む利用者の 2 つの立場で、最新化から、起票または変更ファイルの更新、`doctor.py --strict`、作業ブランチの統合までを模擬リポジトリで行った。
  - 144 通りを試した。統合ポリシー、始めるブランチ（統合ブランチ／作業ブランチ）、未 push のコミットの有無、リモートの進みの有無、未コミットの変更の有無、`pull.rebase` の設定、分岐した場合の取り込み方（merge／rebase）を組み合わせた。

    | 統合ポリシー | 状態 | 件数 | 結果 |
    | :--- | :--- | :--- | :--- |
    | `local-update` | 分岐していない（未 push のコミットだけがある場合を含む） | 46 | そのまま進められ、変更ファイルは正しい |
    | `local-update` | 分岐している（未コミットの変更を統合ブランチへコミットして分岐した 2 通りを含む） | 34 | merge でも rebase でも取り込め、変更ファイルは正しい |
    | `pr-only` | 直接のコミットがない | 32 | 最新になり、変更ファイルは正しい |
    | `pr-only` | 直接のコミットがある | 32 | すべて止まり、統合ブランチは変わらない |

  - `pr-only` で直接のコミットがあり、リモートが進んでいない場合、統合ブランチ上の `git pull --ff-only` は終了コード 0 で成功した。このときも `git log origin/<統合ブランチ>..<統合ブランチ>` で気づけた。
  - 作業ブランチ上の `git fetch origin <統合ブランチ>:<統合ブランチ>` は、未 push のコミットがあるだけで拒否される（リモートが進んでいない場合を含む）。`AGENTS.md` の「上のコマンドが失敗することがある」という説明と、その後の進め方に合っている。
  - `template/AGENTS.md`・`docs/03.spec/04.branching.md` 3 章・ガイド 2 ページの間に、内容の食い違いはない。`plan.md` 2 節の文案は `AGENTS.md` と一字一句同じで、4.1 節・検証方針・ステップ・判断ログとも合っている。ガイドの写しは一致している。
  - `test_pr_only_direct_commit_on_integration_branch_leaks_unlisted` と `test_local_update_changed_files_when_diverged_integration_branch_is_taken_in` は通過した。
- **実行環境**：Linux 7.0.0-48-generic、Git 2.53.0、Python 3.14.4（スクリプトは `uv run` による）。修正の担当とは別のワーカー（`worker-high`）が確認した。
- **未確認事項**：Windows での実行、実際の GitHub / GitLab での操作、`origin` 以外の名前のリモート、2.53.0 以外の Git、全自動テスト（関係する範囲だけを実行）
