---
id: design-round1-003-doctor-cat7-remediation-runbook-and-branch-gap
title: doctor.py Cat 7 の pr-only 時 remediation に Runbook 実施記録非対応と切替案内抜けがある
status: done
created: 2026-12-25 09:37:36
updated: 2026-12-25 21:07:57
severity: major
reviewer: worker-high
---

# doctor.py Cat 7 の pr-only 時 remediation に Runbook 実施記録非対応と切替案内抜けがある

## 対象

- `docs/03.spec/07.scripts.md`（L456）
- 対比：`template/management/scripts/doctor.py`（L165-L169、L1065-L1095）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **Runbook 実施記録の `review/index.md` ズレ時に `--target <チケットID>` となる不整合**：`doctor.py` L165-L169 の `_extract_ticket_id_from_review_index_path()` は `<mgmt>/04.tickets/<ticket_id>/review/index.md` にのみ対応しており、Runbook 実施記録（`<mgmt>/05.runbooks/<slug>/records/<record-id>/review/index.md`）が渡されると `None` を返す。`docs/03.spec/07.scripts.md` L456 の `remediation` 記述も `mode_res.mode == "integration"` かつ `resolved_policy == "pr-only"` 時を含め `<チケットID>` 固定となっており、Runbook 実施記録の `review/index.md` がズレた場合に不正確な修復コマンド（`--target <チケットID>`）が出力される。
- **`pr-only` × `mode_res.mode == "pr"` 時でも非統合ブランチ上とは限らない**：GitHub Actions の `pull_request`（detached HEAD：`current_branch is None`）や統合ブランチ上での `doctor --mode pr` 明示実行（`current_branch == integ`）では、`mode_res.mode == "pr"` であっても `rebuild_indexes.py` の `pr-only` ブランチガードに拒否される状態である。しかし L456 では `s` が一覧 5 ファイルの場合だけ `current_branch == integ` / `current_branch is None` で「作業ブランチまたは管理用ブランチへ切り替えてから」を分岐しており、`s` が `review/index.md`（`mode_res.mode == "pr"`）の場合には切替案内がない。逆に `mode_res.mode == "integration"` を非統合ブランチ上で `--mode integration` 明示指定した場合には、すでに非統合ブランチ上でも切替案内が出る。
- **`is_ambiguous_detached` 時のヒント有無の記述抜け**：L456 は一覧 5 ファイルズレ（`pr-only`）について「`is_ambiguous_detached` 時も一覧 5 ファイルズレには `--mode pr` ヒントを付けない」と明記している一方、`review/index.md` ズレ（`mode_res.mode == "integration"` かつ `resolved_policy == "pr-only"` かつ `is_ambiguous_detached == True`）時の `--mode pr` ヒント有無を明記していない。
- **改善案**：
  - `review/index.md` のターゲット抽出をチケット（`<ticket-id>`）と Runbook 実施記録（`<runbook>/<record-id>`）の双方へ対応させるか、仕様上のプレースホルダを `<対象ID>` としヘルパー拡張を明記すること。
  - `pr-only` 時の `remediation` の切替案内有無を、`mode_res.mode` ではなく一覧 5 ファイル側と同じく `current_branch is None or current_branch == integ` で統一すること。
  - `is_ambiguous_detached == True` かつ `pr-only` 時の `review/index.md` ズレに対する `--mode pr` ヒント有無を明記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-25）
- **理由**：Runbook 実施記録の `review/index.md` ズレや `pr-only` 時の切替案内分岐・`is_ambiguous_detached` 時のヒント有無を統一し、誤修復案内を防ぐため修正する。

## 修正内容

- **修正概要**：`docs/03.spec/07.scripts.md` 5.3 節 Category 7 の `remediation` 仕様を改訂し、`_extract_review_target_from_path()` によるチケット（`<ticket-id>`）・Runbook 実施記録（`<runbook>/<record-id>`）両対応抽出と `<対象ID>` フォールバックを明記した。また `pr-only` 時の切替案内有無を `review/index.md`・一覧 5 ファイル双方で `needs_branch_switch = (current_branch is None or current_branch == integ)` 基準へ統一し、`mode_res.mode == "integration"` かつ `is_ambiguous_detached == True` 時の `--mode pr` ヒント有無（`review/index.md` ズレには付与、一覧 5 ファイルズレには非付与）を明記した。あわせて `plan.md` の判断ログへ設計精緻化内容を記録した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-pr-only-workflow-mode` 上、比較基点 `4729985` からの差分）

## 独立再確認結果

- **判定**：解消（`done`）
- **照合内容**：`docs/03.spec/07.scripts.md` 5.3 節 Category 7 推奨修復手段にて、`_extract_review_target_from_path()` によるチケット（`<ticket-id>`）・Runbook 実施記録（`<runbook>/<record-id>`）両対応抽出と `<対象ID>` フォールバック、`pr-only` 時の切替案内有無の `needs_branch_switch = (current_branch is None or current_branch == integ)` 基準統一（一覧 5 ファイル・`review/index.md` 共通）、および `is_ambiguous_detached == True` 時の `--mode pr` ヒント有無（`review/index.md` ズレには付与・一覧 5 ファイルズレには非付与）が過不足なく明記され、`plan.md` 判断ログにも精緻化内容が記録されていることを確認した。なお、現仕様の優先 1〜4 では `is_ambiguous_detached == True` は detached HEAD（`current_branch is None`）のみのため `not needs_branch_switch` 側の同分岐は現行到達不能だが、矛盾のない防御的記述である。
- **実行環境**：Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8
- **未確認事項**：設計レビュー再確認のため実装変更・自動テスト実行・Windows 11 検証は未実施。対象外周辺文書および Part 2 範囲の本文更新は未照合。
