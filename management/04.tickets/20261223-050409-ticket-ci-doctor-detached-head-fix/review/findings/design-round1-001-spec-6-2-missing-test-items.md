---
id: design-round1-001-spec-6-2-missing-test-items
title: docs/03.spec/07.scripts.md 6.2 の必須検証項目に plan.md の検証観点が一部不足している
status: done
created: 2026-12-24 03:05:02
updated: 2026-12-24 12:58:44
severity: minor
reviewer: worker-high
---

# docs/03.spec/07.scripts.md 6.2 の必須検証項目に plan.md の検証観点が一部不足している

## 対象

- `docs/03.spec/07.scripts.md` 379 行目（第 6.2 節「同期・マーカー・診断」）
- 比較基点：`main`（`3f3ee48`）
- 照合先：[plan.md](../../plan.md) 124〜143 行目（「検証方針」）

## 指摘内容と根拠

`docs/03.spec/07.scripts.md` 379 行目（6.2 必須検証項目）は `--mode {auto,pr,integration}` と CI 環境変数判定の一部を追記しているが、[plan.md](../../plan.md) の「検証方針」で合意した以下の主要観点が未記載である。

- **`remediation` 3 分岐とヒント抑止**：`pr` モード時の `tools/aico rebuild_indexes --scope reviews --target <チケットID>` 案内、優先 4 の未確定 detached HEAD 時の `--mode pr` ヒント、およびタグ push 等の確定時でのヒント抑止。
- **`pr` モードの境界ケース**：`status: done`（未アーカイブ）対象チケットの `review/index.md` 鮮度ドリフト検知、および対象外チケット・全 Runbook 実施記録のスキップ。
- **Git 不在・管理外およびマニフェスト異常**：`git` コマンド不在・`.git` 管理外での非クラッシュと `--mode pr` 誤ヒント抑止、`integration_branch` 欠落・空文字・非文字列時の安全側動作。
- **CI 環境変数の細目**：`GITHUB_REF` の非ブランチ ref（`refs/tags/`・`refs/pull/` 等）除外、`CI=true` / `GITHUB_ACTIONS=true` / `GITLAB_CI=true` 単独設定、`GITHUB_REF_TYPE=branch`＋`GITHUB_REF_NAME`、`GITHUB_EVENT_NAME` 未設定＋`GITHUB_HEAD_REF`。
- **結合テストの環境変数分離**：サブプロセス実行時の `GITHUB_*`・`GITLAB_CI`・`CI`・`CI_*` 一括除外。
- **改善提案**：6.2 の「同期・マーカー・診断」行へ上記検証観点を簡潔に補記すること（なお、詳細な単体ケース一覧は [plan.md](../../plan.md) へ委ねてもよい）。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：`docs/03.spec/07.scripts.md` 第 6.2 節の必須検証項目と `plan.md` の検証方針の整合性を高めるため、`remediation` 3 分岐・ヒント抑止・`status: done` 未アーカイブ対象・`git`/`.git` 不在・マニフェスト異常・非ブランチ ref 除外・CI 環境変数分離を簡潔に補記する。

## 修正内容

- **修正概要**：`docs/03.spec/07.scripts.md` 第 6.2 節「同期・マーカー・診断」行へ、`remediation` 3 分岐と確定時／非 Git 時ヒント抑止、`status: done` 未アーカイブ対象チケットおよび対象外スキップ、`git` 不在／`.git` 管理外・`integration_branch` 異常時の安全側動作、単独 CI 変数・`GITHUB_REF_TYPE=branch`＋`GITHUB_REF_NAME`・`GITHUB_EVENT_NAME` 未設定＋`GITHUB_HEAD_REF`・非ブランチ ref 除外、および結合テストでの親 CI 環境変数分離を補記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：`docs/03.spec/07.scripts.md` 379 行目（第 6.2 節「同期・マーカー・診断」行）で、`remediation` 3 分岐と確定時／非 Git 時ヒント抑止、`pr` モードの `status: done` 未アーカイブ対象チケット検知・対象外スキップ・他カテゴリ非スキップ、`git` 不在／`.git` 管理外・`integration_branch` 異常時の安全側動作、単独 CI 変数・`GITHUB_REF_TYPE=branch`＋`GITHUB_REF_NAME`・`GITHUB_EVENT_NAME` 未設定＋`GITHUB_HEAD_REF`・非ブランチ ref 除外、および結合テストでの親 CI 環境変数分離が補記され、[plan.md](../../plan.md) 124〜143 行目の検証観点と整合していることを確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0（`tests/test_user_guide.py` 11 件通過）
- **未確認事項**：設計再確認のため実装（`doctor.py` / `_lib/indexes.py` / `_lib/git_utils.py`）・結合テスト・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
