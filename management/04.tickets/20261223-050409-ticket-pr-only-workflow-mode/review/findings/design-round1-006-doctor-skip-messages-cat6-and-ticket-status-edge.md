---
id: design-round1-006-doctor-skip-messages-cat6-and-ticket-status-edge
title: doctor.py スキップ確定文言・Cat 6 親子競合境界・ticket_status.py 非統合判定が曖昧
status: done
created: 2026-12-25 09:37:36
updated: 2026-12-25 21:07:57
severity: minor
reviewer: worker-high
---

# doctor.py スキップ確定文言・Cat 6 親子競合境界・ticket_status.py 非統合判定が曖昧

## 対象

- `docs/03.spec/07.scripts.md`（L293、L403、L455）
- 対比：`template/management/scripts/doctor.py`（L931-L959、L1058、L1067-L1122）、`template/management/scripts/_lib/validation.py`（L876）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **`doctor.py` のスキップ文言が一部未確定**：`docs/03.spec/07.scripts.md` L401-L402 は `local-update` / `pr-only` の `pr` モード・対象ブランチ未特定時について確定文言を示している一方、L403（`integration_policy` 不正値 `"invalid"` 時の Category 7 出力）は「`integration_policy` 不正のため一覧鮮度検査をスキップした旨を明記する」と抽象表現にとどまり、`cat7_issue == False` / `True` 別の文言が確定していない。また L455（Category 6 の `pr-only` 免除時および `"invalid"` スキップ時）でも `[OK]` / 補足メッセージの確定文言がない（現行 `doctor.py` L1058 は `if not cat6_issue:` のみ `[OK]` を出力する）。
- **Category 6 の欠落系 / 親子競合系 `remediation` 判定境界が曖昧**：L455 は `local-update` 時の双方向不一致について「欠落系」と「親子食い違い競合」の 2 種の `remediation` を示しているが、現行 `doctor.py` L949-L959（`children` 側チェック）では `target.data.get("parent")` が `None`（未設定＝欠落系、`init --sync-refs` で補完可）なのか別親 ID（競合系、`init --sync-refs` は `AicoError` で停止）なのかの分岐境界が未明記である。また `parent` 側チェック（L931-L942）で P1 の `children` 欠落かつ別親 P2 の `children` に同一子が存在する複合競合時の扱いも未整理である。
- **`ticket_status.py` の `pr-only` 判定における非作業ブランチの扱いが不明瞭**：L293 は `pr-only` かつ `status in ("done", "cancelled")` 時について「統合ブランチ上なら即 `("none", ...)`、作業ブランチ上なら `("aico-ticket-close" / "aico-ticket-cancel", ...)`」と記載しているが、管理用ブランチ・別作業ブランチ・detached HEAD（`current_branch != integration_branch` かつ `current_branch != ticket.branch`）および `ticket.archived == True` の場合の判定式（`current_branch == integration_branch` による分岐か、`ticket.branch` も見るか）が読み取りにくい。
- **改善案**：L403・L455 のスキップ時確定文言（`issue == False` / `True` 双方）、Cat 6 の `parent is None` vs 別親 ID（および複合競合）の判定境界、および `ticket_status.py` の `current_branch == integration_branch` / `!= integration_branch` 基準（`branch != current_branch`・detached HEAD・アーカイブ済み時の挙動）を明記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-25）
- **理由**：`doctor.py` のスキップ確定文言・Category 6 親子競合境界・`ticket_status.py` の非統合ブランチ判定基準を明確にし、実装とテストの期待仕様を確定するため修正する。

## 修正内容

- **修正概要**：`docs/03.spec/07.scripts.md` 4.4 節・5.1 節・5.3 節へ、`ticket_status.py` の `pr-only` 時 `done` / `cancelled` 判定を `ticket.branch` や `archived` によらない `current_branch == integration_branch` の 1 条件基準として明記し、Category 6（`pr-only` 免除・`"invalid"` スキップ）および Category 7（`"invalid"` スキップ）の `issue == False` / `True` 別確定文言と、Category 6 `local-update` 双方向不一致の欠落系 vs 親子食い違い競合（`parent is None`・別親 ID・複数親／複合競合）判定境界を追記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-pr-only-workflow-mode` 上、比較基点 `4729985` からの差分）

## 独立再確認結果

- **判定**：解消（`done`）
- **照合内容**：`docs/03.spec/07.scripts.md` 4.4 節にて `ticket_status.py` の `pr-only` 時 `done` / `cancelled` 判定が `ticket.branch`・`archived` によらない `current_branch == integration_branch` の 1 条件基準として明記され、5.1 節および 5.3 節にて Category 6（`pr-only` 免除・`"invalid"` スキップ）および Category 7（`"invalid"` スキップ）の `issue == False` / `True` 別確定文言が一字一句一致して定義され、Category 6 `local-update` 双方向不一致の欠落系 vs 親子食い違い競合境界（`parent` が `None`・空文字か別親 ID か、および別親 `children` 複合競合）が漏れなく整理されていることを確認した。なお、5.1 節 L405 括弧内の「`review/index.md` 鮮度検査のみ pr モード・対象ブランチ未特定のためスキップしました」は説明的引用であり、実装出力ではバッククォートを含めない想定である。
- **実行環境**：Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8
- **未確認事項**：設計レビュー再確認のため実装変更・自動テスト実行・Windows 11 検証は未実施。対象外周辺文書および Part 2 範囲の本文更新は未照合。
