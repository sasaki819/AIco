---
id: planning-round1-006-integration-test-ci-env-isolation
title: 結合テストでのCI環境変数継承分離が検証方針に明記されていない
status: done
created: 2026-12-23 20:32:49
updated: 2026-12-24 01:44:11
severity: major
reviewer: worker-high
---

# 結合テストでのCI環境変数継承分離が検証方針に明記されていない

## 対象

- [plan.md](../../plan.md) 66〜69 行目（検証方針：結合テスト）
- 比較基点：`main`（`3f3ee48`）
- 照合先：`tests/test_daily_scripts.py`（`run_script` / `run_wrapper` を用いる結合テスト群）

## 指摘内容と根拠

`plan.md` 66〜69 行目の結合テスト計画は、detached HEAD リポジトリ＋一覧ドリフト状態で「環境変数なし」「GitHub Actions PR」「GitLab CI MR」「GitLab CI 統合ブランチ detached HEAD」を切り替えて検証する方針である。  
しかし、テスト実行プロセス自身の環境変数から CI 関連変数（`GITHUB_*`・`GITLAB_CI`・`CI`・`CI_*`）を明示的に除去して子プロセスへ渡す要件が記載されていない。

本機能は CI 環境変数を自動参照する仕様であるため、GitHub Actions や GitLab CI 上で `unittest` を実行するとランナーの環境変数がテスト用サブプロセスへ継承され、「環境変数なし detached HEAD（`WARN`＋`--mode pr` ヒント）」や他社 CI 模擬ケースが誤判定となって失敗する。

- **改善提案**：結合テストの `env` から対象 CI 環境変数を一括除外したうえで各ケースの変数を注入するヘルパー方針を検証方針へ追記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：CI 環境上で `unittest` を実行した際に親プロセスの `GITHUB_*`/`GITLAB_CI`/`CI`/`CI_*` が子プロセスへ継承されて誤判定するのを防ぐため、結合テストの環境変数分離方針を `plan.md` の検証方針へ追記する。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の「ステップ一覧」および「検証方針（結合テスト）」を更新し、サブプロセス起動時の `env` から `GITHUB_*`・`GITLAB_CI`・`CI`・`CI_*` を一括除外するヘルパー方針を明記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：[plan.md](../../plan.md) 119 行目・135 行目で、結合テストのサブプロセス起動時 `env` から `GITHUB_*`・`GITLAB_CI`・`CI`・`CI_*` を一括除外するヘルパー方針が明記され、`tests/helpers.py` の `env` 渡しと整合していることを確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：計画再確認のため実装・自動テスト実行・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
