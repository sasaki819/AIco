---
id: design-round1-001-doctor-mode-pr-spec-contradiction
title: 07.scripts.md の --mode pr 説明が pr-only 時の一覧 5 ファイル常時検査仕様と矛盾
status: done
created: 2026-12-25 09:37:35
updated: 2026-12-25 21:07:57
severity: major
reviewer: worker-high
---

# 07.scripts.md の --mode pr 説明が pr-only 時の一覧 5 ファイル常時検査仕様と矛盾

## 対象

- `docs/03.spec/07.scripts.md`（L392、対比：L402・L456）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **文書内の直接矛盾**：`docs/03.spec/07.scripts.md` L392（5.1 節 `--mode` 引数説明）は `pr` モードについて「PR / MR（非統合ブランチ）コンテキストとして診断し、全体一覧 5 ファイル・対象外チケットおよび全 Runbook 実施記録の `review/index.md` の鮮度チェックをスキップする。」と無条件に記載している。
- 一方、同文書 L402 および L456（5.3 節 Category 7）では、`resolved_policy == "pr-only"` の場合は `pr` モードかつ `target_branch is None` であっても一覧 5 ファイルの静的案内文一致をスキップせず必ず検査し、`review/index.md` の鮮度検査のみスキップする仕様としている（`plan.md` §4 と一致）。
- 実装者や利用者が 5.1 節だけを読むと、`pr-only` 時も一覧 5 ファイルがスキップされると誤認する恐れがある。
- **改善案**：L392 にポリシー別の挙動差（`local-update` 時は一覧 5 ファイルを含めスキップ、`pr-only` 時は一覧 5 ファイルの静的案内文一致を常時検査し `review/index.md` のみ対象外・未特定時にスキップする旨）を明記し、L402・L456 と整合させること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-25）
- **理由**：`07.scripts.md` 内の 5.1 節と 5.3 節の直接矛盾であり、実装者・利用者の誤認を防ぐため修正する。

## 修正内容

- **修正概要**：`docs/03.spec/07.scripts.md` 5.1 節の `--mode pr` 説明をポリシー別へ修正し、`local-update` 時は一覧 5 ファイルを含めスキップ、`pr-only` 時は一覧 5 ファイルの静的案内文一致を常時検査し対象外チケットおよび全 Runbook 実施記録（`target_branch` 未特定時は全 `review/index.md`）のみスキップする仕様として 5.3 節と整合させた。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-pr-only-workflow-mode` 上、比較基点 `4729985` からの差分）

## 独立再確認結果

- **判定**：解消（`done`）
- **照合内容**：`docs/03.spec/07.scripts.md` 5.1 節の `--mode pr` 説明がポリシー別（`local-update` 時は一覧 5 ファイル・対象外チケット・全 Runbook 実施記録 `review/index.md` をスキップ、`pr-only` 時は一覧 5 ファイルの静的案内文一致を常時検査し対象外チケットおよび全 Runbook 実施記録［`target_branch` 未特定時は全 `review/index.md`］のみスキップ）へ修正され、5.3 節 Category 7 本文および新設の `check_index_freshness` 検査範囲表と矛盾なく整合していることを確認した。
- **実行環境**：Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8
- **未確認事項**：設計レビュー再確認のため実装変更・自動テスト実行・Windows 11 検証は未実施。対象外周辺文書および Part 2 範囲（`AGENTS.md`・スキル・`03.workflow`・`06.skills`・ユーザーガイド）の本文更新は未照合。
