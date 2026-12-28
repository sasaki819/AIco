---
id: closing-round8-004-guide-branch-examples-lack-checks
title: ガイドの 2 章以外のコマンド例に確認がなく、作業途中の変更や直接のコミットが PR / MR に混ざる
status: done
created: 2026-12-28 18:44:37
updated: 2026-12-29 02:02:13
severity: minor
reviewer: worker-high
---

# ガイドの 2 章以外のコマンド例に確認がなく、作業途中の変更や直接のコミットが PR / MR に混ざる

## 対象

- `docs/04.user-guide/06.pr-only-workflow.md` と、`template/management/01.manual/` の写し：3 章・6 章・8 章・9 章のコマンド例
- `docs/04.user-guide/01.getting-started.md` の、導入前のコマンド例と、その写し
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- **種類**：手順どおりに進めて、誤りが起きるもの。コミットは失われない。
- 作業途中の変更と直接のコミットの確かめ方は、2 章にしかない。必要な章だけを読んで進めると、確かめないままブランチを作る。
- 6 章と 9 章では、作業途中の変更と直接のコミットの両方が、PR / MR に混ざった。8 章では、直接のコミットだけが混ざった（作業途中の変更は、`update.py` が検出して止まる）。
- 3 章と `01.getting-started.md` は、コマンドの並びが同じである。
- 指摘したワーカーとは別に、親セッションも、ローカルの bare リポジトリで再現した。

### 推奨する直し方

- ブランチを作るコマンド例を、すべて 2 章と同じ形（途中の変更の確認、最新化、直接のコミットの確認、作成）に揃える。
- 形が揃っていることを、1 つのテストで検査する。

## 採否判断（人間選別）

- **判断**：採用（2026-12-28、人間）
- **理由**：今回加えた手順に従うと誤りが起きるため、本チケットで直す。
- **決めたこと**：個別に注意書きを足すと別の箇所が漏れるため、コマンド例の形を揃えて 1 つのテストで検査する。

## 修正内容

- **`06.pr-only-workflow.md` 3・6・8・9 章と、`01.getting-started.md`**（`template/management/01.manual/` の写しも同じ内容）：ブランチを作る例を、2 章と同じ形に揃えた。何か表示された場合の扱いは、コメントで 2 章へ案内する。
- **`06.pr-only-workflow.md` 6 章**：ADR を取り込む例にも、直接のコミットの確認を加えた。
- **`06.pr-only-workflow.md` 2 章**：以降の例も、同じ順に確かめてからブランチを作ることを書いた。
- **テスト**（`tests/test_user_guide.py`）：`test_guide_examples_check_integration_branch_before_using_it` を加えた。ガイドのすべてのコマンド例で、確かめるコマンドが決まった順に並んでいることを検査する。確かめるコマンドを 1 つずつ抜いた書き換えは、すべて検出した。
- **確認**：closing-round8-003 と同じ 32 通りを実行した。直す前の文面では、12 通りで別の変更が PR に入り、5 通りで Git のエラーで止まっていた。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **判定**：解消（2026-12-29）。
- **確かめ方と結果**：[closing-round8-003](closing-round8-003-guide-ch4-manual-commands-branch-from-current-branch.md) と同じ 80 通りで、3・6・8・9 章と `01.getting-started.md` の例のどれでも、別の変更は混ざらなかった。`docs/04.user-guide/` と `template/management/01.manual/` は完全に一致する。
- **検査の確認**：`test_guide_examples_check_integration_branch_before_using_it` を、写しの書き換えで試した。
  - ブランチを作る例と統合ブランチを取り込む例から、確かめるコマンドを 1 行ずつ消す書き換えと、`git log` を後ろへ移す書き換えは、すべて検出した。
  - コメントの言い換えと追加、空行の増減、`git checkout -b` への置き換えは、誤って検出しなかった。
- **実行環境**：Linux 7.0.0-48-generic、Git 2.53.0、Python 3.14.4、uv 0.13.8。修正の担当とは別のワーカー（`worker-high`）が確認した。
- **未確認事項**：Windows での実行、実際の GitHub / GitLab での操作（ローカルの bare リポジトリで代用）、全自動テスト（`tests.test_user_guide` と、今回の差分で変わったテストだけを実行し、通過した）。
