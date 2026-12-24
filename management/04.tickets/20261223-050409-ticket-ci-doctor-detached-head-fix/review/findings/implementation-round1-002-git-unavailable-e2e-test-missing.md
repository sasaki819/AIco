---
id: implementation-round1-002-git-unavailable-e2e-test-missing
title: git コマンド不在時の doctor 結合テストが未追加（plan.md 検証方針との差分）
status: done
created: 2026-12-24 13:31:18
updated: 2026-12-24 21:50:52
severity: minor
reviewer: worker-high
---

# git コマンド不在時の doctor 結合テストが未追加（plan.md 検証方針との差分）

## 対象

- 対象ファイル：`tests/test_daily_scripts.py`（2980〜3092 行、`test_doctor_pr_mode_does_not_skip_other_categories` および `test_doctor_non_git_directory_and_normal_branch_backward_compat`）
- 照合先：`plan.md`（検証方針）、`docs/03.spec/07.scripts.md`（第 6.2 節）
- 比較基点：`main`（`3f3ee48`）

## 指摘内容と根拠

- **事象**：
  - `plan.md` の検証方針に「`.git` 不在・`git` コマンド不在時の非クラッシュと `--mode pr` 誤ヒント抑止」、`docs/03.spec/07.scripts.md` 第 6.2 節に「`git` 不在／`.git` 管理外・`integration_branch` 異常時の安全側動作」と明記されているが、`tests/test_daily_scripts.py` には `.git` 削除後の結合テスト（3080〜3092 行）のみが存在し、`git` コマンド不在環境で `doctor.py` を起動する結合テストが追加されていない。
  - 単体テスト `tests/test_lib.py` の `test_is_inside_git_worktree`（1024〜1025 行）では `is_git_available` のモックで `False` 返却を確認しているものの、`doctor.py` 全体として例外終了せず `data.mode == "integration"` かつ `--mode pr` ヒント非出力になる点は未検証である。
  - 併せて補足すると、`test_doctor_pr_mode_does_not_skip_other_categories`（2980〜3051 行）では `plan.md` 検証方針に列挙された Category 3 の `tools/aico` 実行権限（属性）不備および Category 6 のレビュー指摘不備がテストデータに含まれていない（Cat 3 は `GEMINI.md` と `tools/aico` CRLF、Cat 6 は議事録の `created: bad-date` と CRLF のみ）。
- **根拠**：
  - 実装本体（`template/management/scripts/doctor.py` 267〜301 行・1065〜1100 行）は `git_ok` 再利用・`in_git_worktree` ガードおよび Cat 1〜6 の非スキップを満たしており、本体不具合ではない。
  - ただし `plan.md` 検証方針および仕様書第 6.2 節との間にテストカバレッジの差分が残っている。
- **改善案**：
  - `PATH` から `git` を除外（または `git` を見つけられない最小 `PATH` を設定）して `doctor.py --json` を起動し、クラッシュせず `data.mode == "integration"` かつ鮮度ドリフトの `remediation` に `--mode pr` が含まれないことを検証する結合テストを追加すること（必要に応じ、`test_doctor_pr_mode_does_not_skip_other_categories` へのレビュー指摘不備・`tools/aico` 属性不備の追加も併せて検討すること）。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：`plan.md` 検証方針および `docs/03.spec/07.scripts.md` 6.2 節との整合性を満たすため、`git` コマンド不在時の `doctor.py` 結合テストおよび `test_doctor_pr_mode_does_not_skip_other_categories` への `.gitattributes` 属性不備・レビュー指摘不備テストを追加する。

## 修正内容

- **修正概要**：`tests/test_daily_scripts.py` にて、(1) `test_doctor_non_git_directory_and_normal_branch_backward_compat` へ `PATH` から `git` を除外した detached HEAD 状態の結合テスト（CI 環境変数なし・GitHub Actions PR 併用ともに非クラッシュ・`data["data"]["mode"] == "integration"`・`[実行環境] git コマンドが見つかりません` ERROR・一覧鮮度ドリフトの修復案内が `--mode pr` ヒントなし）を追加し、(2) `test_doctor_pr_mode_does_not_skip_other_categories` へ Category 3 の `.gitattributes` `tools/aico` 属性不備（`eol=crlf` 化）警告検証および Category 6 の `cancelled` レビュー指摘理由空欄エラー検証を追加した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消確認（`status: done`）
- **確認結果**：
  - `tests/test_daily_scripts.py` の `test_doctor_non_git_directory_and_normal_branch_backward_compat`（3141〜3172 行）にて、`PATH` から `git` を除外した環境（`shutil.which("git", path=no_git_path) is None`）で detached HEAD 状態（CI 環境変数なし・GitHub Actions PR 併用）の `doctor.py --json` を起動し、非クラッシュ（終了コード `1`）・`data["data"]["mode"] == "integration"`・`[実行環境] git コマンドが見つかりません` エラー・一覧鮮度ドリフト修復案内から `--mode pr` ヒントが抑止されることが検証されていることを実物照合した。
  - 同ファイルの `test_doctor_pr_mode_does_not_skip_other_categories`（2986〜3086 行）にて、Category 3 の `.gitattributes` `tools/aico` 属性不備（`eol=crlf`）警告および Category 6 の `cancelled` レビュー指摘理由空欄エラーの検証が追加され、`plan.md` 検証方針および `docs/03.spec/07.scripts.md` 第 6.2 節と整合していることを確認した。
  - `python3 -m unittest tests/test_daily_scripts.py -v` を実行し、全 26 件が通過した。
- **実行環境**：Linux（Ubuntu / Kernel 7.0.0-48-generic x86_64）、Python 3.14.4、uv 0.13.8、git 2.53.0
- **未確認事項**：Windows 11 実機での本修正差分単体の再実行（全 102 件の Linux / Windows 11 管理者・通常権限検証は親セッションで完了済み）および実際の GitHub Actions / GitLab CI ランナー上での実動作
