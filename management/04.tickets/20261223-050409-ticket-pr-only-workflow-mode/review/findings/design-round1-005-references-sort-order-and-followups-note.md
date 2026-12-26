---
id: design-round1-005-references-sort-order-and-followups-note
title: _lib/references.py の補完配列順序・canonical_id 引数契約・followups 既存不整合注記が未整備
status: done
created: 2026-12-25 09:37:36
updated: 2026-12-25 21:07:57
severity: minor
reviewer: worker-high
---

# _lib/references.py の補完配列順序・canonical_id 引数契約・followups 既存不整合注記が未整備

## 対象

- `docs/03.spec/07.scripts.md`（L273、L368、L373、L377-L381、L455）
- 対比：`template/management/scripts/update_frontmatter.py`（L230-L238）、`template/management/scripts/doctor.py`（L1053-L1057）、`management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（§1）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **`sync_all_bidirectional_refs()` の配列補完順序が未規定**：`docs/03.spec/07.scripts.md` L377-L381 では補完対象ペア 4 組・事前検証・べき等な原子的書込が定義されているが、相手側配列（`children`・`tickets`・`adrs`・`discussions`）へ不足 ID を追記する際の順序（既存順序維持＋不足 ID 昇順追記か、配列全体の昇順ソートか）が未規定であり、初回実行時の差分が入力走査順に依存する余地がある。
- **`get_record_relations()` の `canonical_id` 引数仕様と異常値耐性の補足不足**：L368 の `get_record_relations(relations_index, kind, canonical_id)` について、`kind == "runbook_record"` の場合は `<runbook>/<record-id>` を渡し `record_id` 単体では一致しない契約を同箇所に明記しておくと誤用を防げる。また `build_relations_index()` において、壊れた記録に空文字・空白のみ・非文字列の参照値が混入した場合に無視してクラッシュしない耐性も明示がない。
- **`followups` の許容種別に関する既存不整合注記の欠落**：`docs/03.spec/07.scripts.md` L273 および L455 は `followups` を「実在検証のみ」と記載し、L373 は `_lib/validation.py` に合わせ `discussion` / `ticket` のみを逆参照対象とするとしている。しかし現行 `update_frontmatter.py` L235 は 5 種別（`ticket`, `discussion`, `adr`, `runbook`, `runbook_record`）、`doctor.py` L1056 は `by_id` 全体（全主記録）を許容しており、`plan.md` §1 で「Part 1 スコープ外」と合意された既存不整合の注記が `07.scripts.md` 内にない。
- **改善案**：配列補完時の決定的ソート方針、`get_record_relations()` の `canonical_id` 例と壊れた値耐性、および `update_frontmatter.py:235` / `doctor.py:1056` の `followups` 許容種別不整合が Part 1 スコープ外である旨の注記をそれぞれ 1 行追記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-25）
- **理由**：`_lib/references.py` の補完配列順序・`canonical_id` 契約・異常値耐性および `followups` 既存不整合（Part 1 スコープ外）の注記を明記し、決定性と誤用防止を担保するため修正する。

## 修正内容

- **修正概要**：`docs/03.spec/07.scripts.md` 4.3 節・4.5 節・5.3 節 Category 6 へ、`get_record_relations()` における `kind == "runbook_record"` の `canonical_id` 契約（`<runbook>/<record-id>`）、`build_relations_index()` の空文字・空白のみ・非文字列参照値の無視耐性、`sync_all_bidirectional_refs()` の決定的配列補完順序（既存有効要素の順序維持＋不足 ID 昇順末尾追記）、および `followups` 許容種別に関する現行実装（`update_frontmatter.py`・`doctor.py`）と `02`章・`_lib/validation.py` の既存差異が Part 1 スコープ外である旨の注記を追記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-pr-only-workflow-mode` 上、比較基点 `4729985` からの差分）

## 独立再確認結果

- **判定**：解消（`done`）
- **照合内容**：`docs/03.spec/07.scripts.md` 4.5 節に `get_record_relations()` の `kind == "runbook_record"` 時 `canonical_id` 契約（`<runbook>/<record-id>`）、`build_relations_index()` の空文字・空白のみ・非文字列参照値無視耐性、`sync_all_bidirectional_refs()` の配列補完順序（既存有効要素の順序維持＋不足 ID 昇順末尾追記）が追記され、4.3 節（`update_frontmatter.py`）・4.5 節・5.3 節 Category 6 の 3 箇所すべてに `followups` 許容種別不整合（`update_frontmatter.py`［5 種別］・`doctor.py`［全主記録 ID］と `02`章・`_lib/validation.py`［`discussion` / `ticket`］の差異）が Part 1 スコープ外である旨の注記が反映されていることを確認した。
- **実行環境**：Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8
- **未確認事項**：設計レビュー再確認のため実装変更・自動テスト実行・Windows 11 検証は未実施。対象外周辺文書および Part 2 範囲の本文更新は未照合。
