---
id: planning-round1-005-references-api-contract-and-runbook-collision
title: _lib/references.py の公開契約・runbook_record キー衝突・archived 扱いが未定義
status: done
created: 2026-12-25 00:13:57
updated: 2026-12-25 08:32:16
severity: major
reviewer: worker-high
---

# _lib/references.py の公開契約・runbook_record キー衝突・archived 扱いが未定義

## 対象

- `management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（§5「片方向参照・逆参照（Backlinks）共通ライブラリ・双方向補完」）
- `management/04.tickets/20261223-050409-ticket-dashboard-html-json-and-pages/index.md`
- `template/management/scripts/doctor.py`（L837-L838、L1053-L1056）
- `template/management/scripts/_lib/validation.py`（L741-L746）
- `template/management/scripts/update_frontmatter.py`（L230-L241）
- `docs/03.spec/02.records-and-templates.md`（L107）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **`runbook_record` のキー衝突**：Runbook 実施記録の `record_id` は `<YYYYMMDD-HHMMSS>-<slug>` 形式であり `runbook_slug` を含まない。別 Runbook 配下に同秒・同 `slug` の実施記録が存在すると、`dict[tuple[str, str], ResolvedRelations]` の `("runbook_record", record_id)` キーおよび `get_record_relations(relations_index, kind, record_id)` が衝突し上書き欠落する（`followup_from` だけ `<runbook>/<record-id>` 形式にしても本体キー衝突は解消しない）。`runbook_record` の正規キーを `("runbook_record", "<runbook>/<record-id>")` に統一する等の設計を明記すべきである。なお現行 `doctor.py:837-838` も `by_id[rec.record_id]` で同種の上書き余地がある。
- **`archived` 記録の扱いが未定義**：`load_relations_index(management_root)` に `include_archived` 引数がなく既定挙動が不明である。除外するとアーカイブ済み議事録・ADR・親子の逆参照が欠落し、含めると `ResolvedRelations` に `archived: bool` 属性がないため後続ダッシュボード側で現役／アーカイブを区別できない。
- **`ResolvedRelations` の型とエッジケース契約の不足**：後続ダッシュボードチケットが直接利用する公開契約であるにもかかわらず、`parent` / `superseded_by`（`str | None`）、`supersedes`（複数旧 ADR 置換を考慮した `tuple[str, ...]` か `str | None` か）、各配列フィールド型、`backlinks` のキー名集合、および複数親矛盾（例：子 C の `parent: P1` と親 P2 の `children: [C]`）が混在した際の `build_relations_index()` の決定的挙動が未定義である。
- **`followups` 許容種別の既存不整合とモジュール依存方向**：現行実装で `runbook_record.followups` の許容種別が不一致（`_lib/validation.py:744` と `docs/03.spec/02.records-and-templates.md:107` は `discussion` / `ticket` のみ、`update_frontmatter.py:235` は 5 種別、`doctor.py:1054` は `by_id` 全種別）であり、`_lib/references.py` がどの種別を逆参照対象とするか整理が必要である。また循環 import を防ぐため `_lib/references.py` → `_lib/validation.py` の単方向依存制約も明記すべきである。

## 採否判断（人間選別）

- **判断**：採用（2026-12-25 人間承認）
- **理由**：後続ダッシュボードチケットが依存する `_lib/references.py` の公開契約・`runbook_record` キー衝突防止・`archived` 扱い・`followups` 種別・モジュール依存方向を `plan.md` で確定するため。

## 修正内容

- **修正概要**：`plan.md` §1・§5・判断ログを改訂し、`_lib/references.py` → `_lib/validation.py` の単方向依存、`runbook_record` の正規キー `("runbook_record", "<runbook>/<record-id>")` を返す `canonical_record_key()`、`ResolvedRelations` の全フィールド型・`archived` 属性・`BACKLINK_KEYS`、`load_relations_index(..., include_archived=True)`・`get_record_relations()` 契約、複数親矛盾時の決定的挙動、`followup_from` 逆参照対象を仕様どおり `discussion` / `ticket` のみとする整理（`update_frontmatter.py:235` の既存差異はスコープ外明記）を確定した。
- **関連コミット**：未コミット（比較基点 `4729985`＋作業ツリー修正）

## 独立再確認結果

- **判定**：解消確認済み（2026-12-25、`worker-high`）
- **照合根拠**：
  - `plan.md` §5 に `_lib/references.py` → `_lib/validation.py` の単方向依存制約と、`runbook_record` の正規キー `("runbook_record", f"{rec.runbook_slug}/{rec.record_id}")` を返す `canonical_record_key()` が明記されている。`_lib/validation.py` の `collect_records()`（L580-L625 周辺）で全 `runbook_record`（アーカイブ済み含む）に `runbook_slug` が設定されることを実物確認した。
  - `ResolvedRelations` の全フィールド型・`archived: bool`・`BACKLINK_KEYS`・`supersedes: tuple[str, ...]`・`load_relations_index(..., include_archived=True)`・`get_record_relations()` 契約、および複数親矛盾時の決定的挙動が確定している。
  - `followup_from` 逆参照対象を仕様（`docs/03.spec/02.records-and-templates.md:107`）と `_lib/validation.py:744` に合わせて `discussion` / `ticket` のみに限定し、既存 `update_frontmatter.py:235` の差異を `plan.md` §1 の対象外へ明記済みであることを確認した。
  - 備考：`ResolvedRelations.followup_from` の格納値形式（`canonical_id` か `record_id` か）については、新規指摘（`planning-round2-002`）として分離起票する。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：計画レビュー再確認のため、実装コード・自動テスト実行・Windows 11 検証は未実施。
