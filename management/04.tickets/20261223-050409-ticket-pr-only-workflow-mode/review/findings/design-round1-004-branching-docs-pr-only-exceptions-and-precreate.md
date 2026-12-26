---
id: design-round1-004-branching-docs-pr-only-exceptions-and-precreate
title: 05.branching.md と 04.branching.md の pr-only 責務表に例外更新と先行起票時の branch 規定が不足
status: done
created: 2026-12-25 09:37:36
updated: 2026-12-25 21:07:57
severity: minor
reviewer: worker-high
---

# 05.branching.md と 04.branching.md の pr-only 責務表に例外更新と先行起票時の branch 規定が不足

## 対象

- `docs/02.policy/05.branching.md`（L77）
- `docs/03.spec/04.branching.md`（L45-L46、L77-L78）
- 対比：`docs/03.spec/02.records-and-templates.md`（L111-L117）、`docs/03.spec/07.scripts.md`（L227）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **作業ブランチ禁止欄と `pr-only` 例外更新の見かけ上の矛盾**：`docs/03.spec/02.records-and-templates.md` L111-L117 および `docs/03.spec/07.scripts.md` L227 では、Runbook 実施記録から引き継ぐ `create_ticket.py --followup-from` の `followups` 追記（単方向キーのため維持）、`--supersedes` の旧 ADR 更新、および `archive_record.py` を `pr-only` での例外更新として定めている。しかし `docs/02.policy/05.branching.md` L77 および `docs/03.spec/04.branching.md` L45 の `pr-only` 作業ブランチ禁止欄は「共有記録（議事録・ADR・Runbook）」／「全体の共有情報（議事録・ADR・Runbook本体）」とのみ記載しており、`create_ticket.py --followup-from` を作業ブランチで実行する例外への注記が欠けている。
- **先行起票（許容形）時の `branch` 属性値の補足不足**：`docs/03.spec/04.branching.md` L77-L78 は「管理用または起票用ブランチを作成・切替し、チケットを起票（`status: open`）して先に PR / MR マージする」とあるが、その際の `branch` 値は起票用ブランチ名とは異なってよい（`--branch` 省略で `feature/<チケットID>` 等の将来作業ブランチ名とする）旨の明記がない。そのため `docs/03.spec/07.scripts.md` L240 の `create_ticket.py`（`not branch_matches_current` 時の補足案内）との連動が読み取りにくい。
- **未着手チケット中止ブランチの補足不足**：`docs/03.spec/04.branching.md` L46（`pr-only` 管理用ブランチ）は未着手課題の先行起票（`status: open`）を挙げているが、着手前の `open` チケットを `status: cancelled` へ中止する場合のブランチ（管理用ブランチで可）が `local-update` 側（L59）に比べて明記されていない。
- **改善案**：作業ブランチ禁止欄へ `--followup-from` 例外（Runbook 実施記録 `followups` 追記）の注記を添え、L77-L78 に先行起票時の `branch` 設定方針を 1 文補足し、L46 に未着手チケット中止（`status: cancelled`）を追記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-25）
- **理由**：`05.branching.md`・`04.branching.md` と `02` / `07` 章の整合を取り、`--followup-from` 例外・先行起票時 `branch`・未着手チケット中止ブランチを明記するため修正する。

## 修正内容

- **修正概要**：`docs/02.policy/05.branching.md`（L77）および `docs/03.spec/04.branching.md`（L45）の `pr-only` 作業ブランチ禁止欄へ `--followup-from` による Runbook 実施記録の単方向 `followups` 追記を例外として注記した。あわせて `docs/03.spec/04.branching.md` の管理用ブランチ責務欄（L45-L46）へ未着手チケット（`status: open`）の中止（`status: cancelled`）を追記し、3.2 節「許容形（起票のみ先行マージ）」（L77）へ先行起票時の `branch` 属性設定方針と `create_ticket.py` 補足案内の連動を明記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-pr-only-workflow-mode` 上、比較基点 `4729985` からの差分）

## 独立再確認結果

- **判定**：解消（`done`）
- **照合内容**：`docs/02.policy/05.branching.md`（§3.1 `pr-only` 作業ブランチ禁止欄）および `docs/03.spec/04.branching.md`（§2.2 `pr-only` 作業ブランチ禁止欄）に `--followup-from` による Runbook 実施記録の単方向 `followups` 追記例外が明記され、`04.branching.md` §2.2 管理用ブランチ欄に未着手チケット（`status: open`）の中止（`status: cancelled`）、§3.2 許容形に先行起票時の `branch` 設定方針と `create_ticket.py` 補足案内連動が追記され、`02`章・`07`章と整合していることを確認した。
- **実行環境**：Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8
- **未確認事項**：設計レビュー再確認のため実装変更・自動テスト実行・Windows 11 検証は未実施。対象外周辺文書および Part 2 範囲の本文更新は未照合。
