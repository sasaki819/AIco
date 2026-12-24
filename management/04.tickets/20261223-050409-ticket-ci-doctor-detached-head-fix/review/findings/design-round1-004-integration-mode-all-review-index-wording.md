---
id: design-round1-004-integration-mode-all-review-index-wording
title: integration モードの「全 review/index.md」表記が archived/ 除外仕様と紛らわしい
status: done
created: 2026-12-24 03:05:02
updated: 2026-12-24 12:58:45
severity: minor
reviewer: worker-high
---

# integration モードの「全 review/index.md」表記が archived/ 除外仕様と紛らわしい

## 対象

- `docs/03.spec/07.scripts.md` 299・358 行目（第 5.1 節・第 5.3 節）
- `docs/04.user-guide/04.user-guide.md` 86 行目（第 6 章 表内）
- `template/management/01.manual/04.user-guide.md` 86 行目（同一内容）
- 比較基点：`main`（`3f3ee48`）
- 照合先：`template/management/scripts/_lib/indexes.py` 248 行目、`docs/03.spec/07.scripts.md` 252 行目

## 指摘内容と根拠

`integration` モードは `rebuild_indexes(ctx, scope="all", dry_run=True)` を実行するが、実物 `template/management/scripts/_lib/indexes.py` 248 行目は `collect_records(mgmt, include_archived=False)` であり、`archived/` 配下の記録は鮮度検査から除外される（`docs/03.spec/07.scripts.md` 252 行目にも「`archived/` 配下は除外する」と明記されている）。

- しかし `docs/03.spec/07.scripts.md` 299・358 行目および `docs/04.user-guide/04.user-guide.md` 86 行目（同期先含む）では「全 `review/index.md`」と記載されており、特に 358 行目では直後の `pr` モード側だけ「未アーカイブ全チケット」と限定しているため、`integration` モードは `archived/` 配下も検査する印象を与える。
- **改善提案**：「未アーカイブの全 `review/index.md`」（または「`archived/` を除く全 `review/index.md`」）へ表現を揃えること。`docs/04.user-guide/04.user-guide.md` と `template/management/01.manual/04.user-guide.md` を完全一致で同期すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：`archived/` 除外仕様（`include_archived=False`）と整合させるため、`docs/03.spec/07.scripts.md`・`docs/04.user-guide/04.user-guide.md`・`template/management/01.manual/04.user-guide.md` の該当表記を「未アーカイブの全 `review/index.md`」へ統一する。

## 修正内容

- **修正概要**：`docs/03.spec/07.scripts.md`（5.1・5.3 節）、`docs/04.user-guide/04.user-guide.md`（第 6 章表内）、および同期先 `template/management/01.manual/04.user-guide.md` の表記を「未アーカイブの全 `review/index.md`」へ統一した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：`docs/03.spec/07.scripts.md` 299 行目・358 行目、`docs/04.user-guide/04.user-guide.md` 86 行目、および `template/management/01.manual/04.user-guide.md` 86 行目の `integration` モード記述がいずれも「未アーカイブの全 `review/index.md`」へ統一され、`archived/` 除外仕様（`include_archived=False`）と整合していること、およびガイドと配布マニュアルの完全一致（`tests/test_user_guide.py` 11 件通過）を確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0（`tests/test_user_guide.py` 11 件通過）
- **未確認事項**：設計再確認のため実装（`doctor.py` / `_lib/indexes.py` / `_lib/git_utils.py`）・結合テスト・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
