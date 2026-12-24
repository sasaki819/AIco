---
id: design-round1-005-spec-3e-github-ref-empty-after-strip
title: docs/03.spec/07.scripts.md 優先 3e の GITHUB_REF 条件文が除去後空文字除外規則と境界で不整合
status: done
created: 2026-12-24 03:05:02
updated: 2026-12-24 12:58:45
severity: minor
reviewer: worker-high
---

# docs/03.spec/07.scripts.md 優先 3e の GITHUB_REF 条件文が除去後空文字除外規則と境界で不整合

## 対象

- `docs/03.spec/07.scripts.md` 340 行目（第 5.2 節 優先 3e）
- 比較基点：`main`（`3f3ee48`）
- 照合先：`docs/03.spec/07.scripts.md` 313・325 行目、[plan.md](../../plan.md) 40・64・80 行目

## 指摘内容と根拠

`docs/03.spec/07.scripts.md` 313 行目は、`GITHUB_REF` について「`"refs/heads/"` で始まる値のみプレフィックスを除去して使用し、`"refs/heads/"` で始まらない値（`refs/tags/`・`refs/pull/` 等）および除去後に空文字となる値は未設定（`None`）として次候補へ進む」と規定している。

- 一方、340 行目（優先 3e）の条件列は「`"refs/heads/"` 始まりで統合ブランチ以外」となっており、`GITHUB_REF="refs/heads/"` のような除去後空文字値が文字どおりには一致する表現になっている（実装時にプレフィックス除去前の `startswith("refs/heads/")` のみで判定すると 313 行目の空文字除外と食い違う）。
- また同セルの `target_branch` 列も、[plan.md](../../plan.md) 80 行目および 325 行目（優先 1）にある「`refs/tags/`・`refs/pull/` 等は `None` として次候補へ進む」の明示が省かれている。
- **改善提案**：340 行目（優先 3e）の条件列を「`"refs/heads/"` 始まりかつ除去後非空で統合ブランチ以外」とし、`target_branch` 列にも `refs/tags/`・`refs/pull/` 等および除去後空文字は `None` として次候補へ進む旨を明示すること（あわせて `resolve_doctor_mode()` 実装時も除去後非空を条件とすること）。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：`docs/03.spec/07.scripts.md` 優先 3e の条件列を「`"refs/heads/"` 始まりかつ除去後非空で統合ブランチ以外」とし、`target_branch` 列にも非ブランチ ref および除去後空文字を `None` として次候補へ進む旨を明記する。

## 修正内容

- **修正概要**：`docs/03.spec/07.scripts.md` 第 5.2 節の優先 3e 条件列を「`"refs/heads/"` 始まりかつ除去後非空で統合ブランチ以外」へ修正し、`target_branch` 列にも `refs/tags/`・`refs/pull/` 等および除去後空文字は `None` として次候補へ進む旨を明記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：`docs/03.spec/07.scripts.md` 340 行目（第 5.2 節 優先 3e）の条件列が「`"refs/heads/"` 始まりかつ除去後非空で統合ブランチ以外」へ修正され、`target_branch` 列にも `refs/tags/`・`refs/pull/` 等および除去後空文字は `None` として次候補へ進む旨が明記されており、313 行目・325 行目および [plan.md](../../plan.md) 40・64・80 行目の規則と境界まで一致していることを確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0（`tests/test_user_guide.py` 11 件通過）
- **未確認事項**：設計再確認のため実装（`doctor.py` / `_lib/indexes.py` / `_lib/git_utils.py`）・結合テスト・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
