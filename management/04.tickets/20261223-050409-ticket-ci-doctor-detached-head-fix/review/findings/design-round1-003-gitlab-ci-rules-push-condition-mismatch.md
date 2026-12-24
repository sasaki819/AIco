---
id: design-round1-003-gitlab-ci-rules-push-condition-mismatch
title: docs/04.user-guide/04.user-guide.md の GitLab CI rules が本文記述（push のみ）と一致していない
status: done
created: 2026-12-24 03:05:02
updated: 2026-12-24 12:58:45
severity: minor
reviewer: worker-high
---

# docs/04.user-guide/04.user-guide.md の GitLab CI rules が本文記述（push のみ）と一致していない

## 対象

- `docs/04.user-guide/04.user-guide.md` 117 行目・124〜126 行目（第 6 章「GitLab CI の最小構成例」）
- `template/management/01.manual/04.user-guide.md` 117 行目・124〜126 行目（同一内容）
- 比較基点：`main`（`3f3ee48`）
- 照合先：[plan.md](../../plan.md) 109 行目

## 指摘内容と根拠

本文 117 行目は「`merge_request_event` と統合ブランチの `push` のみに絞ることで、MR 作成・更新時にブランチパイプラインと MR パイプラインが二重実行されるのを防げます。」と記述しているが、126 行目の YAML ルールは次のとおりである。

```yaml
  rules:
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
    - if: '$CI_COMMIT_BRANCH == "main" || $CI_COMMIT_BRANCH == "develop"'
```

- 2 行目に `$CI_PIPELINE_SOURCE == "push"` 条件がないため、統合ブランチ上の `schedule`・`web`・`api`・`trigger` 等のパイプラインでもジョブが起動する（feature ブランチへの push との二重実行防止自体は成立する）。
- **改善提案**：本文に合わせる場合は 126 行目を `- if: '$CI_PIPELINE_SOURCE == "push" && ($CI_COMMIT_BRANCH == "main" || $CI_COMMIT_BRANCH == "develop")'` とし、手動・定期実行等も含めて許容する意図であれば本文 117 行目の「`push` のみ」を「統合ブランチのブランチパイプライン」等へ修正すること。同期先 `template/management/01.manual/04.user-guide.md` も同時更新すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：GitLab CI 最小構成例の `rules:` 2 行目へ `$CI_PIPELINE_SOURCE == "push"` を追加し、本文の「`merge_request_event` と統合ブランチの `push` のみ」および GitHub Actions 例と一致させる（同期先も同時更新する）。

## 修正内容

- **修正概要**：`docs/04.user-guide/04.user-guide.md` および同期先 `template/management/01.manual/04.user-guide.md` の GitLab CI 最小構成例 `rules:` 2 行目を `- if: '$CI_PIPELINE_SOURCE == "push" && ($CI_COMMIT_BRANCH == "main" || $CI_COMMIT_BRANCH == "develop")'` へ修正し、本文記述と一致させた。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：`docs/04.user-guide/04.user-guide.md` 126 行目の GitLab CI `rules:` 2 行目が `- if: '$CI_PIPELINE_SOURCE == "push" && ($CI_COMMIT_BRANCH == "main" || $CI_COMMIT_BRANCH == "develop")'` へ修正され、117 行目の「`merge_request_event` と統合ブランチの `push` のみに絞る」記述と一致していること、および `template/management/01.manual/04.user-guide.md` が `diff -u` 差分ゼロ・`tests/test_user_guide.py` 11 件通過で完全同期されていることを確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0（`tests/test_user_guide.py` 11 件通過）
- **未確認事項**：設計再確認のため実装（`doctor.py` / `_lib/indexes.py` / `_lib/git_utils.py`）・結合テスト・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
