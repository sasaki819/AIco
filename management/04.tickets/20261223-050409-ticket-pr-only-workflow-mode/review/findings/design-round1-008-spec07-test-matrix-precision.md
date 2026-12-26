---
id: design-round1-008-spec07-test-matrix-precision
title: 07.scripts.md 6.2 節の必須テストケースに条件限定漏れと誤読リスクがある
status: done
created: 2026-12-25 09:37:36
updated: 2026-12-25 21:07:57
severity: minor
reviewer: worker-high
---

# 07.scripts.md 6.2 節の必須テストケースに条件限定漏れと誤読リスクがある

## 対象

- `docs/03.spec/07.scripts.md`（L475、L479）
- 対比：`docs/03.spec/07.scripts.md`（L455-L456）、`management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（検証方針）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **`local-update` 限定条件の欠落（L475）**：「衝突・原子的更新・ガード」行の「作業ブランチ上で統合ブランチ専用スクリプトや `rebuild_indexes.py --scope all` が拒否され、`--allow-non-integration` で解除できること。」に `（local-update 時）` の限定がなく、`pr-only`（統合ブランチ拒否かつ解除不可）と対立して読める。
- **Category 6 / 7 スキップ範囲の略記による誤読リスク（L479）**：「`doctor.py` の `integration_policy` 不正値継続診断（`data["integration_policy"] == "invalid"`・Category 2 `ERROR`・Category 6/7 スキップ）」と略記されている。本文（L455-L456）では Category 6 の実在・種別チェックおよび Category 7 の相対リンク・Markdown 構造チェックは継続し、双方向一致・一覧鮮度のみをスキップする仕様である。
- **`ticket_status.py` の `branch != current_branch` 検証観点の省略（L479）**：`plan.md` 検証方針は「`pr-only` で `branch != current_branch` の `done` / `cancelled` チケット判定を検証する」と明記しているが、L479 では「`pr-only` での `done` / `cancelled` 判定」とのみ略記されている。
- **改善案**：L475 に `（local-update 時）` を付記し、L479 のスキップ表記を「Category 6 双方向一致・Category 7 一覧鮮度のみスキップ（実在・リンク・構造検査は継続）」へ具体化し、`ticket_status.py` 欄へ `branch != current_branch` の条件を明記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-25）
- **理由**：`07.scripts.md` 6.2 節テスト表の条件限定漏れと略記による誤読リスクを解消し、`plan.md` 検証方針と一致させるため修正する。

## 修正内容

- **修正概要**：`docs/03.spec/07.scripts.md` 6.2 節の「衝突・原子的更新・ガード」へ `（local-update 時）` を付記し、「運用モード（`integration_policy`）・逆参照・マージ方式」の Category 6/7 スキップ表記を「Category 6 双方向一致・Category 7 一覧鮮度のみスキップ（参照実在・相対リンク・Markdown 構造検査は継続）」へ具体化するとともに、Category 7 の Runbook 実施記録・`current_branch` 基準切替案内・`is_ambiguous_detached` ヒント有無、および `ticket_status.py` の `branch != current_branch` を含む `done` / `cancelled` 判定観点を追記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-pr-only-workflow-mode` 上、比較基点 `4729985` からの差分）

## 独立再確認結果

- **判定**：解消（`done`）
- **照合内容**：`docs/03.spec/07.scripts.md` 6.2 節「衝突・原子的更新・ガード」へ `（local-update 時）` が付記され、「運用モード（`integration_policy`）・逆参照・マージ方式」の Category 6/7 スキップ表記が「Category 6 双方向一致・Category 7 一覧鮮度のみスキップ（参照実在・相対リンク・Markdown 構造検査は継続）」へ具体化され、あわせて Category 7（Runbook 実施記録抽出・`current_branch` 基準切替案内・`is_ambiguous_detached` ヒント有無）および `ticket_status.py` の `branch != current_branch` 検証観点が `plan.md` 検証方針と整合する形で追記されたことを確認した。
- **実行環境**：Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8
- **未確認事項**：設計レビュー再確認のため実装変更・自動テスト実行・Windows 11 検証は未実施。対象外周辺文書および Part 2 範囲の本文更新は未照合。
