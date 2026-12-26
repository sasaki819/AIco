---
id: planning-round1-006-sync-all-bidirectional-refs-edge-cases
title: sync_all_bidirectional_refs の矛盾範囲・アーカイブ扱い・戻り値・原子的更新が未定義
status: done
created: 2026-12-25 00:13:57
updated: 2026-12-25 08:32:16
severity: major
reviewer: worker-high
---

# sync_all_bidirectional_refs の矛盾範囲・アーカイブ扱い・戻り値・原子的更新が未定義

## 対象

- `management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（§5 `sync_all_bidirectional_refs`・`doctor.py` Cat 6・`init.py`）
- `template/management/scripts/doctor.py`（L768、L933-L1051）
- `template/management/scripts/_lib/validation.py`（L717-L825）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **矛盾検出範囲の網羅性不足**：`plan.md` §5 は「1 子チケットに複数親が競合する矛盾時は fail-closed 停止」とのみ記載しているが、以下も矛盾・異常ケースとして扱いの明記が必要である。
  - 子 C の `parent: P1` に対し別親 P2 の `children` が C を含む食い違い、および複数親の `children` が同一子 C を指すケースの双方を矛盾扱いとするか。
  - 壊れた参照 ID（不存在）・種別違い・自己参照が残存している際に fail-closed 停止するかスキップするか。
- **`archived/` 配下の記録を補完対象に含めるか未定義**：現行 `doctor.py:768` は `collect_records(..., include_archived=True)` で双方向一致を検査する。`sync_all_bidirectional_refs()` が `archived/` を除外すると、`pr-only` → `local-update` 切替後に `doctor.py` Cat 6 で `ERROR` が残る。逆に含める場合はアーカイブ済み記録の参照配列・`updated` 更新を許容する旨を明記する必要がある。
- **原子的更新・べき等性・戻り値基準・対象外キーが未定義**：全ファイルの事前検証・競合検査完了後に一括書き込みする手順（部分更新防止）、差分がないファイルへ書き込まないべき等性（`updated` 不変）、戻り値 `list[str]` の基準（リポジトリルート相対 POSIX パスか管理ルート相対か）、および `followups` / `superseded_by` を補完対象外とする明記が不足している。
- **片側削除時の制約と `remediation` の整合**：`pr-only` では相手側へ書き戻さないため、`local-update` 時代等に双方向記録された参照を `pr-only` で片側のみ `--remove` すると逆参照から再び現れ続ける制約の明記が必要である。また `doctor.py` Cat 6 の `remediation`（`tools/aico init --sync-refs`）では複数親矛盾が自動解消できないため、その補足案内も検討すべきである。

## 採否判断（人間選別）

- **判断**：採用（2026-12-25 人間承認）
- **理由**：`sync_all_bidirectional_refs()` の矛盾検出範囲・`archived/` 対象化・事前全検証後一括書込・べき等性・戻り値基準・片側削除制約を `plan.md` で確定するため。

## 修正内容

- **修正概要**：`plan.md` §5・判断ログを改訂し、`sync_all_bidirectional_refs()` について `include_archived=True` でのアーカイブ済み記録対象化、双方向ペア 4 組のみ対象（`followups`・`superseded_by` 除外）、全書込前の壊れた参照・自己参照・2 種の複数親矛盾（複数親 `children` 競合および `parent` と別親 `children` 食い違い）の fail-closed 全列挙停止、差分ファイルのみの原子的・べき等一括書込、戻り値（`ctx.repo_root` 相対 POSIX パス昇順）、`pr-only` での片側 `--remove` 制約、および `doctor.py` Cat 6 の欠落／親子競合別 `remediation` 出し分けを明記した。
- **関連コミット**：未コミット（比較基点 `4729985`＋作業ツリー修正）

## 独立再確認結果

- **判定**：解消確認済み（2026-12-25、`worker-high`）
- **照合根拠**：
  - `plan.md` §5 に `collect_records(ctx.management_root, include_archived=True)` によるアーカイブ済み記録の補完対象化（`updated` 補完含む）、および双方向ペア 4 組限定（`followups`・`superseded_by` 除外）が明記され、現行 `doctor.py:768` と整合している。
  - 全書込前の事前検証（壊れた参照 ID・種別違い・自己参照・複数親 `children` 競合・子 `parent` と別親 `children` 食い違い）の fail-closed 全列挙停止、差分ファイルのみの `write_text_atomic()` 一括書込（べき等性）、戻り値（`ctx.repo_root` 相対 POSIX パス昇順）が確定している。
  - `pr-only` での片側 `--remove` 時に逆参照から再出現する制約と、`doctor.py` Cat 6 の欠落系・親子食い違い競合別 `remediation` 出し分けが明記されている。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：計画レビュー再確認のため、実装コード・自動テスト実行・Windows 11 検証は未実施。
