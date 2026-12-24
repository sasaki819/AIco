---
id: planning-round2-001-github-ref-non-heads-prefix-exclusion
title: GITHUB_REF の refs/heads/ 除去が非ブランチ ref を除外しない表現になっている
status: done
created: 2026-12-24 01:43:42
updated: 2026-12-24 02:07:03
severity: minor
reviewer: worker-high
---

# GITHUB_REF の refs/heads/ 除去が非ブランチ ref を除外しない表現になっている

## 対象

- [plan.md](../../plan.md) 40 行目・64 行目（優先 1 の 2）・80 行目（優先 3e）
- 比較基点：`main`（`3f3ee48`）

## 指摘内容と根拠

修正後の [plan.md](../../plan.md) 64 行目（優先 1：`--mode pr` 明示指定）および 80 行目（優先 3e：`--mode auto`）は、`target_branch` 候補を「`GITHUB_REF` の `"refs/heads/"` 除去名」と記述している。  
また 40 行目の正規化規則も「空文字（および `"refs/heads/"` 除去後に空文字となる値）は未設定（`None`）として扱うこと」とのみ規定している。

Python の `str.removeprefix("refs/heads/")` はプレフィックス不一致時に元の文字列をそのまま返す。  
そのため、`"refs/heads/"` 始まりに限定する制約が明記されていないと、以下のケースで非ブランチ ref が `target_branch` へ誤採用される。

- タグコンテキスト（`GITHUB_REF="refs/tags/v1.0.0"`、`GITHUB_HEAD_REF` 未設定）で `--mode pr` を明示した場合、`target_branch` が `"refs/tags/v1.0.0"` となる。
- 優先 3e で `GITHUB_REF="refs/pull/123/merge"`・`GITHUB_HEAD_REF` 未設定・`GITHUB_REF_TYPE="branch"`・`GITHUB_REF_NAME="feature/x"` の場合、`target_branch` が `"refs/pull/123/merge"` となり 3 番目の `GITHUB_REF_NAME` 候補へ進めない。

- **改善提案**：[plan.md](../../plan.md) 40 行目・64 行目・80 行目で、`GITHUB_REF` からブランチ名を取り出す条件を「`"refs/heads/"` で始まる場合のみプレフィックスを除去して使用し、それ以外（`refs/tags/`・`refs/pull/` 等）は未設定（`None`）として次候補へ進む」と明記し、単体テストへ `refs/tags/`・`refs/pull/` 入力ケースを追加すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：`GITHUB_REF` からブランチ名を取り出す際に `refs/tags/`・`refs/pull/` 等の非ブランチ ref が `removeprefix` で誤採用されるのを防ぐため、`"refs/heads/"` 始まり限定と単体テストケースを `plan.md` へ明記する。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の「合意した仕様 2・3（優先 1 および優先 3e）」および「検証方針（単体テスト）」を更新し、`GITHUB_REF` からブランチ名を取り出す条件を `"refs/heads/"` 始まりに限定（`refs/tags/`・`refs/pull/` 等は `None` として次候補へ進む）し、`refs/tags/`・`refs/pull/` 入力の単体テスト観点を追記した。あわせて `doctor.py` の既存 `git_ok` 行番号誤記（250 行目 → 247 行目）および `is_inside_git_worktree()` 先頭の `is_git_available()` ガードを反映した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：[plan.md](../../plan.md) 40 行目・64 行目（優先 1 の 2）・80 行目（優先 3e）で、`GITHUB_REF` からブランチ名を取り出す条件が `"refs/heads/"` 始まりに限定され、非ブランチ ref（`refs/tags/`・`refs/pull/` 等）および除去後空文字を未設定（`None`）として次候補へ進む仕様へ統一されたことを確認した。また 127 行目の単体テスト観点へ `GITHUB_REF="refs/tags/..."`・`GITHUB_REF="refs/pull/..."` 入力ケースが追加され、18 行目（`is_inside_git_worktree()` 先頭の `is_git_available()` ガード）および 100 行目（`template/management/scripts/doctor.py` 247 行目の `git_ok` 再利用）も実物と一致していることを確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：計画再確認のため実装・自動テスト実行・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
