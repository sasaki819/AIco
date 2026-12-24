---
id: planning-round1-003-merge-group-integration-rationale
title: merge_group（優先3a）をintegration判定とする根拠が未記載でMerge Queue失敗の恐れがある
status: done
created: 2026-12-23 20:32:48
updated: 2026-12-24 01:44:11
severity: major
reviewer: worker-high
---

# merge_group（優先3a）をintegration判定とする根拠が未記載でMerge Queue失敗の恐れがある

## 対象

- [plan.md](../../plan.md) 25 行目・76〜81 行目（優先順位表 3a および判断ログ）
- 比較基点：`main`（`3f3ee48`）
- 照合先：`docs/04.user-guide/04.user-guide.md` 36〜38 行目、[ADR](../../../../03.adr/20261223-050356-adr-pr-only-workflow-and-dashboard-policy.md)

## 指摘内容と根拠

`plan.md` 25 行目の優先 3a は、`GITHUB_ACTIONS == "true"` かつ `GITHUB_EVENT_NAME == "merge_group"` を `integration` 判定としている。  
しかし、`plan.md` 76〜81 行目の判断ログには `merge_group` を `integration` とした採用理由が記録されていない。

現行の直接コミット型ルール（`docs/04.user-guide/04.user-guide.md` 36〜38 行目）では、作業ブランチ上で全体一覧を更新せず、統合ブランチへマージしたあとに一覧を再生成する。  
GitHub Merge Queue の `merge_group` は統合ブランチへのマージ前に仮想マージコミット上で実行されるため、作業ブランチ PR に一覧更新が含まれない状態のまま `integration` 判定すると、単体 PR（`pull_request`）は通過するのに `merge_group` で `doctor --strict` が失敗してマージ不能になる恐れがある。

- **改善提案**：`merge_group` をマージ前検証として `pr` 扱いにするか、一覧更新済み前提として `integration` 扱いにするかを人間確認のうえで判断ログへ明記すること（`integration` を維持する場合は、直接コミット型の Merge Queue で `doctor --strict` が失敗する制約をユーザーガイドへ併記すること）。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：直接コミット型の Merge Queue（`merge_group`）で一覧未更新の PR が `doctor --strict` 失敗によりマージ不能となるのを防ぐため、`merge_group` を `pr` 判定（対象ブランチ `None`）へ変更し、判断ログへ根拠を明記する。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の優先順位表（優先 3a）で `GITHUB_EVENT_NAME == "merge_group"` を `pr` 判定（`target_branch=None`、`is_ambiguous_detached=False`）へ変更し、「判断ログ」および「検証方針」へ直接コミット型の Merge Queue 失敗防止と統合ブランチ `push` での全体検証担保の根拠を明記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：[plan.md](../../plan.md) 76 行目（優先 3a）・127 行目・136 行目・152 行目で、`GITHUB_EVENT_NAME == "merge_group"` を `pr` 判定（`target_branch=None`・`is_ambiguous_detached=False`）へ変更し、直接コミット型の Merge Queue で `doctor --strict` 失敗によりマージ不能になるリスク回避および統合ブランチ `push` での全体検証担保の根拠が判断ログへ記録されたことを確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：計画再確認のため実装・自動テスト実行・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
