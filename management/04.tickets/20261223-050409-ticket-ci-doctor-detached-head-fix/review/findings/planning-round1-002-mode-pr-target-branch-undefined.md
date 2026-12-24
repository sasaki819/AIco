---
id: planning-round1-002-mode-pr-target-branch-undefined
title: 優先1（--mode pr明示指定）の対象ブランチ解決ルールが未定義
status: done
created: 2026-12-23 20:32:48
updated: 2026-12-24 01:44:11
severity: major
reviewer: worker-high
---

# 優先1（--mode pr明示指定）の対象ブランチ解決ルールが未定義

## 対象

- [plan.md](../../plan.md) 21 行目・35 行目（合意した仕様 2. 実行コンテキストの判定優先順位）
- 比較基点：`main`（`3f3ee48`）
- 照合先：`template/management/scripts/_lib/indexes.py` 334〜353 行目

## 指摘内容と根拠

`plan.md` 21 行目は、`--mode pr` 明示指定時の対象ブランチ名を「取得可能ならローカルブランチ名または CI ヘッドブランチ名、不可なら `None`」とのみ定義しており、実装時に挙動が分岐する。

- **統合ブランチ上での明示 `--mode pr`**：`current_branch == integration_branch` のときに `current_branch` をそのまま対象ブランチへ使うか `None` にするかが未定義である。
- **CI ヘッドブランチ名の解決対象と優先順位**：どの環境変数をどの順で参照するか（`GITHUB_ACTIONS == "true"` 時の `GITHUB_HEAD_REF`、`GITLAB_CI == "true"` 時の `CI_MERGE_REQUEST_SOURCE_BRANCH_NAME` のみか、`GITHUB_REF` の `refs/heads/` 除去や `CI_COMMIT_BRANCH` を含むか）が未定義である。
- **`pull_request_target` 時の明示 `--mode pr`**：`plan.md` 35 行目は PR ヘッドを明示 checkout する場合に `--mode pr` を使う方針を示すが、`GITHUB_REF` がベースブランチを指す同イベントで `GITHUB_HEAD_REF` を確実に採用する保証が表に記載されていない。
- **空値・空白のみ値の正規化**：`"   "` や `"refs/heads/"` のような空ブランチ名を `None` とする規則が未記載である。

- **改善提案**：優先 1（`--mode pr`）の対象ブランチ解決順を確定し、統合ブランチ名に一致した場合の扱い（例：`None` とする）および空白／空値正規化を明記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：実装時の挙動ぶれを防ぐため、`--mode pr` 明示指定時の対象ブランチ解決順・`integration_branch` 一致時の除外規則・`pull_request_target` 時の扱い・空白／空値正規化を `plan.md` へ明記する。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の「合意した仕様 2〜3（優先 1：`--mode pr`）」および「検証方針」を更新し、`--mode pr` 明示指定時の `target_branch` 解決順（`current_branch` → GitHub Actions 変数 → GitLab CI 変数 → `None`）、`integration_branch` 一致除外、`pull_request_target` 時の `GITHUB_HEAD_REF` 採用、および `.strip()`・空文字／`"refs/heads/"` 正規化を明記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：[plan.md](../../plan.md) 40 行目・62〜66 行目で、`--mode pr` 明示指定時の `target_branch` 解決順（`in_git_worktree` 時の `current_branch` → GitHub Actions → GitLab CI → `None`）、統合ブランチ一致時の除外、`pull_request_target` 時の `GITHUB_HEAD_REF` 優先採用、および `.strip()`・空文字／`"refs/heads/"` 正規化が明記されたことを確認した。なお、非 `"refs/heads/"` 形式の `GITHUB_REF`（`refs/tags/`・`refs/pull/`）を候補から除外する制約不足は優先 3e と共通のため、[planning-round2-001](planning-round2-001-github-ref-non-heads-prefix-exclusion.md) として新規登録した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：計画再確認のため実装・自動テスト実行・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
