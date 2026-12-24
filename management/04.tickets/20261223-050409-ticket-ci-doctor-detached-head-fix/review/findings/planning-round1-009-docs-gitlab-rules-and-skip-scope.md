---
id: planning-round1-009-docs-gitlab-rules-and-skip-scope
title: GitLab CI例のrules欠落・branch_exists前提説明・スキップ範囲記述が不正確
status: done
created: 2026-12-23 20:32:49
updated: 2026-12-24 01:44:12
severity: minor
reviewer: worker-high
---

# GitLab CI例のrules欠落・branch_exists前提説明・スキップ範囲記述が不正確

## 対象

- [plan.md](../../plan.md) 9 行目・41 行目・45 行目・50 行目
- 比較基点：`main`（`3f3ee48`）
- 照合先：`docs/04.user-guide/04.user-guide.md` 105〜113 行目、`template/management/scripts/_lib/git_utils.py` 61〜70 行目、`template/management/scripts/_lib/indexes.py` 280〜316 行目・339〜353 行目

## 指摘内容と根拠

実物コードおよび既存ドキュメントとの間に以下の 3 点の不足・不正確さがある。

- **GitLab CI 最小構成例の `rules:` 欠落**：現行 `docs/04.user-guide/04.user-guide.md` 105〜113 行目には `rules:` がないため、そのままでは `CI_PIPELINE_SOURCE == "merge_request_event"` の MR パイプライン自体が起動しない。`plan.md` 50 行目の拡充方針に、`rules:`（MR パイプラインと統合ブランチ push、二重実行防止）を明記すべきである。
- **`branch_exists()` 前提説明の正確性**：`git_utils.py` 61〜70 行目の `branch_exists()` は `refs/heads/<integration>` または `refs/remotes/origin/<integration>` の存在のみを確認する。したがって、`fetch-depth: 0` / `GIT_DEPTH: 0` であっても single-branch や refspec 制限等で統合ブランチの ref が未取得なら `ERROR` となり得る一方、shallow clone（`depth=1`）でも対象 ref があれば通過する。「`fetch-depth: 0` 等または統合ブランチの明示 `git fetch` が必須」という説明を、ref 取得の必要条件に即して正確に記述すべきである。
- **`pr` モードのスキップ範囲記述**：`plan.md` 9 行目・41 行目は「全体一覧 5 ファイルは検査しない」と記すが、実物 `indexes.py` 280〜316 行目・339〜353 行目では `pr` モード（旧作業ブランチ扱い）時に、全体一覧 5 ファイルに加えて「対象ブランチ不一致の他チケットおよび全 Runbook 実施記録の `review/index.md`」も鮮度検査対象外となる。

- **改善提案**：GitLab CI 例の `rules:` 要件、`branch_exists()` の ref 取得条件、および `pr` モードでの鮮度スキップ範囲を正確に記述すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：ドキュメントと仕様の正確性を高めるため、GitLab CI 最小構成例の `rules:` 要件、`branch_exists()` の ref 取得条件、および `pr` モードの鮮度スキップ範囲（全体一覧 5 ファイル・他チケット・全 Runbook 実施記録の `review/index.md`）を `plan.md` へ正確に反映する。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の「合意した仕様 1・4・5」および「ステップ一覧」「判断ログ」を更新し、GitLab CI 最小構成例の `rules:` 要件、`branch_exists()` の `refs/heads/`・`refs/remotes/origin/` 前提条件、および `pr` モードのスキップ範囲（全体一覧 5 ファイル・対象外チケットおよび全 Runbook 実施記録の `review/index.md`）を正確に記述した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：[plan.md](../../plan.md) 8 行目・95 行目・109 行目・111 行目・153 行目で、GitLab CI 例の `rules:`（MR・統合ブランチ `push`・二重実行防止）、`branch_exists()` の `refs/heads/`・`refs/remotes/origin/` 前提条件（`template/management/scripts/_lib/git_utils.py` 61〜70 行目と整合）、および `pr` モードのスキップ範囲（全体一覧 5 ファイル・対象外チケットおよび全 Runbook 実施記録の `review/index.md`）が正確に記述されたことを確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：計画再確認のため実装・ドキュメント実体更新・自動テスト実行・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
