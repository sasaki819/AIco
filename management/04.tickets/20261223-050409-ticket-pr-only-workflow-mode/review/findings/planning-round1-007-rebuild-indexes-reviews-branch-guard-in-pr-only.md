---
id: planning-round1-007-rebuild-indexes-reviews-branch-guard-in-pr-only
title: pr-only 時の rebuild_indexes --scope reviews --target のブランチガードに抜け穴
status: done
created: 2026-12-25 00:13:57
updated: 2026-12-25 08:32:16
severity: major
reviewer: worker-high
---

# pr-only 時の rebuild_indexes --scope reviews --target のブランチガードに抜け穴

## 対象

- `management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（§3「ブランチガード仕様」表）
- `template/management/scripts/rebuild_indexes.py`（L45-L46）
- `management/03.adr/20261223-050356-adr-pr-only-workflow-and-dashboard-policy.md`（決定事項 2「作業ブランチ完結」）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **表の継承表現による抜け穴**：`plan.md` §3 表の `local-update` 行は `rebuild_indexes.py（--scope reviews --target 除く）` を対象とし、`pr-only` 行は「上記 9 スクリプト＋…」と参照している。このまま読むと、`pr-only` においても `--scope reviews --target <対象>` だけは統合ブランチ上で実行許可されるように解釈できる。
- **ADR および他スクリプトとの不整合**：`rebuild_indexes.py --scope reviews --target` は `review/index.md` を書き換える変更系操作である。同じレビュー系変更スクリプトである `create_review_finding.py`・`record_review_run.py` を `pr-only` で統合ブランチ拒否している設計、および ADR 決定事項 2「作業ブランチ完結」と矛盾する。`pr-only` では `--scope`・`--target` の有無を問わず統合ブランチおよび detached HEAD での実行を拒否する仕様へ明確化する必要がある。

## 採否判断（人間選別）

- **判断**：採用（2026-12-25 人間承認）
- **理由**：`pr-only` 時に `rebuild_indexes.py` が `--scope`・`--target` の有無を問わず統合ブランチおよび detached HEAD を拒否する仕様へ `plan.md` §3 表を明確化するため。

## 修正内容

- **修正概要**：`plan.md` §3 表から曖昧な継承表記を廃止し、全対象スクリプトを明示列挙したうえで、`pr-only` 時は `rebuild_indexes.py` が `--scope`・`--target` の有無を問わず（`--scope reviews --target <対象>` を含む）すべての呼び出しで統合ブランチおよび detached HEAD（非 Git 作業ツリー含む）を拒否する仕様へ明確化した。
- **関連コミット**：未コミット（比較基点 `4729985`＋作業ツリー修正）

## 独立再確認結果

- **判定**：解消確認済み（2026-12-25、`worker-high`）
- **照合根拠**：
  - `plan.md` §3 表から曖昧な継承表現が削除され、`template/management/scripts/` 配下の全変更系スクリプト 15 本（読取専用 `doctor.py`・`ticket_status.py` を除く全対象）および `installer/upgrade.py` が漏れなく明示列挙されていることを実物一覧と突合した。
  - `pr-only` 行で `rebuild_indexes.py` が `--scope`・`--target` の有無を問わず全呼び出しで統合ブランチ・detached HEAD（非 Git 作業ツリー含む）を拒否し、強制解除不可である旨が太字で明確化され、ADR 決定事項 2「作業ブランチ完結」と整合している。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：計画レビュー再確認のため、実装コード・自動テスト実行・Windows 11 検証は未実施。
