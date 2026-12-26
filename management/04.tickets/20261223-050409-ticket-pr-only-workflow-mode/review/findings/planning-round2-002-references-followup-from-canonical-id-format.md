---
id: planning-round2-002-references-followup-from-canonical-id-format
title: ResolvedRelations.followup_from に格納する識別子形式（canonical_id か record_id か）が未明記
status: done
created: 2026-12-25 08:32:20
updated: 2026-12-25 08:43:05
severity: minor
reviewer: worker-high
---

# ResolvedRelations.followup_from に格納する識別子形式（canonical_id か record_id か）が未明記

## 対象

- `management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（§5 `canonical_record_key`・`ResolvedRelations`・`build_relations_index`）
- `management/04.tickets/20261223-050409-ticket-dashboard-html-json-and-pages/index.md`
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **`followup_from` の識別子形式が未明記**：round1-005 修正で `plan.md` §5 へ `runbook_record` の正規キー `("runbook_record", f"{rec.runbook_slug}/{rec.record_id}")` と `ResolvedRelations.canonical_id` が導入されたが、`followup_from: tuple[str, ...]` に格納する要素が `f"{rec.runbook_slug}/{rec.record_id}"`（`canonical_id`）なのか `rec.record_id` なのかが明記されていない。
- 実装時に `rec.record_id` を格納すると、別 Runbook 間に同秒・同 `slug` の実施記録が存在する場合に逆参照元（`followup_from`）から実施記録を一意特定できず、`canonical_record_key()` 導入の狙いが崩れる。後続ダッシュボードチケットが直接参照する公開契約としても曖昧さが残る。
- **改善案**：`plan.md` §5 の `build_relations_index()` 算出規則へ、`followup_from` には引き継ぎ元 `runbook_record` の `canonical_id`（`f"{rec.runbook_slug}/{rec.record_id}"`）を昇順・重複排除して格納する旨を明記すること。

## 採否判断（人間選別）

- **判断**：採用（2026-12-25 人間承認）
- **理由**：`ResolvedRelations.followup_from` の格納値形式を `canonical_id`（`f"{rec.runbook_slug}/{rec.record_id}"`）と `plan.md` へ明記し、別 Runbook 間 ID 衝突を防止するため。

## 修正内容

- **修正概要**：`plan.md` §5 の `build_relations_index()` 算出規則へ、`ResolvedRelations.followup_from` および `backlinks["followup_from"]` に引き継ぎ元 `runbook_record` の `canonical_id`（`f"{rec.runbook_slug}/{rec.record_id}"`）を重複排除・昇順ソートして格納する旨を明記した。
- **関連コミット**：未コミット（比較基点 `4729985`＋作業ツリー修正）

## 独立再確認結果

- **判定**：解消（`status: done` へ更新）
- **確認結果**：
  - `plan.md` §5（L183-184）に、`ResolvedRelations.followup_from` および `backlinks["followup_from"]` へ格納する要素が引き継ぎ元 `runbook_record` の `canonical_id`（`f"{rec.runbook_slug}/{rec.record_id}"`）を重複排除・昇順ソートしたタプルである旨が明記されたことを確認した。
  - `plan.md` §5 の `canonical_record_key(rec)`（`("runbook_record", f"{rec.runbook_slug}/{rec.record_id}")`）および `get_record_relations(relations_index, kind, canonical_id)` との整合を確認した。
  - `template/management/scripts/_lib/validation.py` の `collect_records()`（L603・L609・L620・L626）で、`runbook_record` の `runbook_slug` に通常・アーカイブ済み全経路で `d.name` が設定されることを確認した。
  - 同 `SCHEMA_KEYS`（L44 以降）で `discussion` および `ticket` に frontmatter キー `followup_from` は存在しないため、`ResolvedRelations.followup_from` と `backlinks["followup_from"]` が同一要素となる仕様と矛盾しないことを確認した。
  - 後続チケット `20261223-050409-ticket-dashboard-html-json-and-pages/index.md` との制約衝突がないことを確認した。
- **新規指摘**：なし
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：計画フェーズの再確認のため、`_lib/references.py` の実装コード・自動テスト実行・Windows 11 検証は未実施。
