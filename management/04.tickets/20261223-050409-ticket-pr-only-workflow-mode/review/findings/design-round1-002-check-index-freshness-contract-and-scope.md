---
id: design-round1-002-check-index-freshness-contract-and-scope
title: check_index_freshness の契約・review_freshness_skipped 伝達・pr-only 検査範囲が未定義
status: done
created: 2026-12-25 09:37:36
updated: 2026-12-25 21:07:57
severity: major
reviewer: worker-high
---

# check_index_freshness の契約・review_freshness_skipped 伝達・pr-only 検査範囲が未定義

## 対象

- `docs/03.spec/07.scripts.md`（L456）
- 対比：`template/management/scripts/_lib/indexes.py`（L423-L550）、`template/management/scripts/doctor.py`（L1065-L1102）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **`check_index_freshness()` の契約と `review_freshness_skipped` の受け渡し未定義**：`docs/03.spec/07.scripts.md` L456 には内部変数 `review_freshness_skipped = True` が登場するが、`check_index_freshness()` の公開シグネチャ変更有無（`integration_policy` 引数を渡すか、内部で `ctx.manifest` を解決するか）、および `review_freshness_skipped` を `doctor.py` 側と `_lib/indexes.py` 側のどちらで判定・返却するかが未記載である。
- **現行 `rebuild_indexes()` との整合**：現行 `_lib/indexes.py` L531 は `resolved_mode == "integration"` 時に `rebuild_indexes(ctx, scope="all", dry_run=True)` を呼ぶ。しかし `scope="all"` は一覧 5 ファイルに加えて全 `review/index.md` も走査する。`pr-only` かつ `mode == "pr"`・`target_branch is None` で一覧 5 ファイルの静的案内文一致のみを検査するための走査対象（`dashboard`・`discussions`・`adr`・`tickets`・`runbooks` の 5 スコープ限定）を明記しないと、誤って `review/index.md` まで検査する実装になり得る。
- **`pr-only` 時の `review/index.md` 検査範囲の曖昧さ**：L456 の「`mode_res.mode == "integration"` または `target_branch` 一致時は一覧 5 ファイルの静的案内文一致と対応する `review/index.md` を検査する」という記述は、以下のケースを区別できていない。
  - `mode == "integration"` 時：未アーカイブの全チケットおよび全 Runbook 実施記録の `review/index.md` を検査するのか。
  - `mode == "pr"` かつ `target_branch` 非空時：当該ブランチに一致するチケット（`done` / `cancelled` 含む）の `review/index.md` のみを検査し、不一致チケットおよび全 Runbook 実施記録の `review/index.md` はスキップするのか（一致するチケットが 0 件の管理用ブランチ等では `review/index.md` 0 件検査で `review_freshness_skipped` は `False` とするのか `True` とするのか）。
- **改善案**：`check_index_freshness()` の引数・責務境界と 5 スコープ限定走査を明記し、`pr-only` 時の `(mode, target_branch)` 組み合わせごとの一覧 5 ファイルおよび `review/index.md`（チケット／Runbook 実施記録）の検査・スキップ表を追加すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-25）
- **理由**：`check_index_freshness()` の契約・5 スコープ限定走査・`review_freshness_skipped` の責務境界を確定し、実装時の検査漏れ・過剰検査を防ぐため修正する。

## 修正内容

- **修正概要**：`docs/03.spec/07.scripts.md` 5.3 節直下へ `#### 一覧鮮度チェック（check_index_freshness）の契約と検査範囲` を新設し、公開シグネチャ（`integration_policy: str | None = None` 追加）、戻り値 `list[str]` と呼び出し元 `doctor.py` 側での `review_freshness_skipped` 判定責務、一覧 5 スコープ（`dashboard`・`discussions`・`adr`・`tickets`・`runbooks`）限定走査、および `pr-only` 時の `(mode, target_branch)` 別検査範囲表を明記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-pr-only-workflow-mode` 上、比較基点 `4729985` からの差分）

## 独立再確認結果

- **判定**：解消（`done`）
- **照合内容**：`docs/03.spec/07.scripts.md` 5.3 節直下に `#### 一覧鮮度チェック（check_index_freshness）の契約と検査範囲` が追加され、公開シグネチャ（`integration_policy: str | None = None`）、戻り値 `list[str]` と呼び出し元 `doctor.py` 側での `review_freshness_skipped` / `freshness_skipped` 判定責務、`pr-only` かつ `mode == "pr"` 時の一覧 5 スコープ限定走査（`dashboard`・`discussions`・`adr`・`tickets`・`runbooks`、定義順・重複排除）、および `(mode, target_branch)` 別の検査範囲表（`target_branch` 非空で一致 0 件時は `review_freshness_skipped = False` の 0 件検査扱い）が明確に定義されたことを確認した。
- **実行環境**：Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8
- **未確認事項**：設計レビュー再確認のため実装変更・自動テスト実行・Windows 11 検証は未実施。対象外周辺文書および Part 2 範囲の本文更新は未照合。
