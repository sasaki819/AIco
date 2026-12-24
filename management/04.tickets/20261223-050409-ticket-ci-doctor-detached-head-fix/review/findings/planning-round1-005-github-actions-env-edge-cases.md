---
id: planning-round1-005-github-actions-env-edge-cases
title: 優先3c〜3gのGitHub/GitLab環境変数判定に非対称性とエッジケース未規定がある
status: done
created: 2026-12-23 20:32:49
updated: 2026-12-24 01:44:11
severity: major
reviewer: worker-high
---

# 優先3c〜3gのGitHub/GitLab環境変数判定に非対称性とエッジケース未規定がある

## 対象

- [plan.md](../../plan.md) 26〜32 行目・64 行目（優先順位表 3b〜3g および単体テスト観点）
- 比較基点：`main`（`3f3ee48`）

## 指摘内容と根拠

`plan.md` 26〜32 行目の優先順位表（3b〜3g）には、以下の非対称性と未規定のエッジケースがある。

- **3c と 3d の `GITHUB_REF_TYPE` / `GITHUB_REF_NAME` 非対称性**：3c は `GITHUB_REF_TYPE == "branch" かつ GITHUB_REF_NAME == "<integration>"` を判定するが、3d は `GITHUB_REF` のみを見る。`GITHUB_REF` 未設定で `GITHUB_REF_TYPE == "branch"` かつ `GITHUB_REF_NAME != "<integration>"` のみ渡された場合に、3d へ一致せず優先 4（`integration`）へ誤フォールバックする。
- **3d の `target_branch` 優先順位と「未設定」の定義**：`GITHUB_HEAD_REF` と `GITHUB_REF`（`refs/heads/` 除去名）が両方ある場合にどちらを優先するか、また「`GITHUB_EVENT_NAME` 未設定」が空文字 `""` を含むかが曖昧である。
- **タグ push の扱い**：GitHub Actions（`GITHUB_REF` が `"refs/tags/"` 始まり、または `GITHUB_REF_TYPE == "tag"`）および GitLab CI（`CI_COMMIT_TAG` 非空）は 3a〜3g のいずれにも一致せず優先 4（未確定）へ落ちる。結果として、タグコミットの鮮度 `WARN` に対して「PR / 非統合ブランチでの実行時は `--mode pr` を指定してください」という不適切なヒントが出る。
- **`GITHUB_ACTIONS == "true"` と `GITLAB_CI == "true"` 両立時の評価順**：3a〜3d のいずれにも一致しなかった場合に 3e〜3g へフォールスルーするか打ち切るかが未規定である。
- **前後空白トリムと空文字正規化**：各環境変数の `.strip()` や、空文字を `None` として扱うルールが未記載である。

- **改善提案**：上記エッジケース（特に 3d の `GITHUB_REF_TYPE`/`GITHUB_REF_NAME` 対称化、`target_branch` 優先順、タグ push の扱い、フォールスルー可否、空白トリム）を表・本文および単体テスト観点へ明記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：優先 3d の `GITHUB_REF_TYPE`/`GITHUB_REF_NAME` 対称化、`target_branch` 優先順、タグ push の `integration` 確定扱い（誤ヒント抑止）、両社 CI 変数併用時の評価順、および空白・空文字正規化を `plan.md` と単体テスト観点へ明記する。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の「合意した仕様 2〜3」および「判断ログ」「検証方針」を更新し、優先 3e の `GITHUB_REF_TYPE`/`GITHUB_REF_NAME` 対称化、`target_branch` 優先順、タグ push（3c/3g：`integration` かつ `is_ambiguous_detached=False`）、両社 CI 変数両立時の GitHub → GitLab フォールスルー順、および全変数の `.strip()`・空文字正規化を明記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：[plan.md](../../plan.md) 40 行目・78〜89 行目・124〜127 行目・154 行目で、優先 3e の `GITHUB_REF_TYPE`/`GITHUB_REF_NAME` 対称化、`target_branch` 優先順、タグ push（3c/3g：`integration` かつ `is_ambiguous_detached=False`）、`GITHUB_ACTIONS` と `GITLAB_CI` 両立時のフォールスルー順、および全変数の `.strip()`・空文字正規化が定義されたことを確認した。なお、非 `"refs/heads/"` 形式の `GITHUB_REF` を `target_branch` 候補から除外する制約不足は優先 1 と共通のため、[planning-round2-001](planning-round2-001-github-ref-non-heads-prefix-exclusion.md) として新規登録した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：計画再確認のため実装・自動テスト実行・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
