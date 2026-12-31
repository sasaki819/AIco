---
id: implementation-round3-001-spec-07-missing-managed-dir-symlink-check
title: 仕様書 07 Category 6 に追加実装された管理対象ディレクトリシンボリックリンク検知とスキップ仕様が未記載である
status: done
created: 2026-12-31 09:01:56
updated: 2026-12-31 14:47:07
severity: minor
reviewer: worker-high
---

# 仕様書 07 Category 6 に追加実装された管理対象ディレクトリシンボリックリンク検知とスキップ仕様が未記載である

## 対象

- `docs/03.spec/07.scripts.md`（L504、第 5.3 節 Category 6 表・関連する第 6.2 節の必須検証項目）
- 関連実装：`template/management/scripts/doctor.py`（L232-338, L1058, L1133-1143, L1259-1264, L1475-1482）
- 比較基点：`4f9e40a`（作業ツリー上の未コミット差分を対象）

## 指摘内容と根拠

`implementation-round2-001` の修正により、`doctor.py` Category 6 に `_find_managed_symlink_dirs()` が追加され、管理対象ディレクトリ自体がシンボリックリンクの場合を `ERROR` 検知し、種別に応じて相互参照・一覧鮮度検査をスキップする挙動が実装された。  
しかし、`docs/03.spec/07.scripts.md` L504（Category 6 表）には「管理対象論理パス上のシンボリックリンク禁止（破損・リポジトリ外・リポジトリ内を問わず通常ファイル違反の `ERROR` として報告）」とファイル単位の記述しかなく、以下の実実装仕様が未記載である。

1. **管理対象ディレクトリのシンボリックリンク `ERROR` 検知範囲**：
   - `record_dir`：`02.discussions`・`03.adr`・`04.tickets`・`05.runbooks`・各 `archived/`・チケット／Runbook／実施記録の各ディレクトリ・`records/`・`records/archived/`
   - `review_dir`：チケットおよび Runbook 実施記録の `review/`・`review/findings/`
   - `other_dir`：`01.manual/`・`templates/`（`optional-skills/` を除外）・チケットの `notes/`
   - これらがシンボリックリンクの場合、Category 6 で `管理対象ディレクトリにシンボリックリンクは許可されていません（通常ディレクトリである必要があります）` を `ERROR` 報告する。
2. **相互参照・一覧鮮度スキップとの連動**：
   - `record_dir` がシンボリックリンクの場合は `refs_skipped = True` となり、Category 6 の相互参照検査および Category 7 の一覧鮮度検査をスキップする。
   - `review_dir` がシンボリックリンクの場合は `has_symlink_review_dir = True` となり、Category 7 の一覧鮮度検査（`index_inputs_unreadable`）をスキップする。
   - Category 5 では `review/` ディレクトリ自体がシンボリックリンクの場合も `unread_marked` へ追加し、追跡読込をスキップする。

推奨修正：

- `docs/03.spec/07.scripts.md` L504（Category 6 表）および必要に応じて第 5.3 節「読み込めないファイルの扱い」・第 6.2 節（必須検証項目）へ、上記管理対象ディレクトリのシンボリックリンク `ERROR` 検知範囲と、Category 5 / 6 / 7 のスキップ連動仕様を実実装と一致するよう追記すること。
- あわせて `_lib/indexes.py` の `rebuild_indexes()`（`_sync_review_index()`）・`check_index_freshness()` が `review/` ディレクトリ自体および `review/index.md` のシンボリックリンクをスキップする挙動も必要に応じ反映すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-31 人間承認）
- **理由**：round2 で追加実装した管理対象ディレクトリシンボリックリンク検知およびスキップ連動仕様を仕様書 `07.scripts.md` へ反映し、実装と仕様を完全に一致させるため。

## 修正内容

- `docs/03.spec/07.scripts.md` の第 5.3 節（Category 5・Category 6 表、「行わない検査」、「一覧鮮度チェック（`check_index_freshness`）の契約と検査範囲」）および第 6.2 節（必須検証項目）へ、管理対象ディレクトリ（`record_dir`・`review_dir`・`other_dir`）のシンボリックリンク `ERROR` 検知範囲、Category 5/6/7 のスキップ連動、および `_lib/indexes.py` の `review/`・`review/index.md` シンボリックリンクスキップ仕様を追記した（作業ツリー上・未コミット）。

## 独立再確認結果

- **判定**：解消（`status: done`）
- **確認日時・実施者**：2026-12-31（`worker-high`・独立コンテキスト）
- **確認結果**：
  - `docs/03.spec/07.scripts.md` の Category 5 表（L503）・Category 6 表（L504）・「行わない検査」（L528-529）・「一覧鮮度チェック（`check_index_freshness`）の契約と検査範囲」（L561）・第 6.2 節（L589）を、`template/management/scripts/doctor.py`（L232-338, L1056-1062, L1133-1143, L1257-1262, L1473-1482）および `template/management/scripts/_lib/indexes.py`（L497-503, L578-589）実物と照合し、指摘事項がすべて一致して反映されていることを確認した。
  - `_find_managed_symlink_dirs()` の `record_dir`（`02.discussions`・`03.adr`・`04.tickets`・`05.runbooks`・各 `archived/`・チケット／Runbook／実施記録ディレクトリ・`records/`・`records/archived/`）・`review_dir`（チケットおよび Runbook 実施記録の `review/`・`review/findings/`）・`other_dir`（`01.manual/`・`templates/`［`optional-skills/` 除外］・チケットの `notes/`）の検知範囲と、`ERROR` 報告・Category 5/6/7 スキップ連動が実実装どおり記載されている。
  - `_lib/indexes.py` の `rebuild_indexes()`（`_sync_review_index()`）および `check_index_freshness()` が `review/` ディレクトリ自体・`review/index.md` のシンボリックリンクを追跡読込・書換せずスキップする挙動も仕様書へ反映されている（`integration` モードは `_sync_review_index()` 経由で両種別をスキップ、`pr` モードはチケットのみ検査・スキップ）。
  - `check_links_in_file()` および `check_markdown_structure()` を `docs/03.spec/07.scripts.md` へ実行し、リンク切れ・構造不備が 0 件であることを確認した。
  - `docs/03.spec/07.scripts.md` の `4f9e40a` からの追加行（20 行）に禁止語・敬体混在がないことを確認した。
  - `python3 -m unittest -v tests/test_daily_scripts.py -k symlink`（`test_doctor_and_freshness_ignore_symlinked_review_dir_with_skip` 含む 6 件）を実行し、全 6 件通過（4.813s）を確認した。
- **非ブロッカー所見（新規起票対象外）**：
  - `docs/03.spec/07.scripts.md` L528-529（「行わない検査」）は `record_dir`／`review_dir` シンボリックリンクを明記済みだが、管理対象ファイル自体がシンボリックリンクの場合のスキップ連動（`doctor.py` L1257-1262 の `has_symlink_record` ファイル側・`has_symlink_finding`・`has_symlink_index`）は「読み込めないファイル」（L509-512）とあわせて将来の文書整理時に明記する余地がある。
  - `other_dir` は `_walk_subdirs()` により `01.manual/`・`templates/`（`optional-skills/` 除外）配下の再帰サブディレクトリおよび非 `.md` 破損シンボリックリンクも対象とする。
  - `review/findings/` がシンボリックリンクの状態で `rebuild_indexes.py --scope reviews` を単体実行すると、`collect_review_findings()`（`validation.py` L883）が空リストを返すため `review/index.md` の指摘表が空に書き換わる可能性がある（`doctor.py` では `has_symlink_review_dir` により一覧鮮度検査がスキップされる）。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト `worker-high`・実物照合＋Markdown 構造／リンク検査＋`tests/test_daily_scripts.py -k symlink` 6 件通過）
- **未確認事項**：全自動テストスイート再実行・`tools/aico doctor --strict`・Windows 11（管理者／通常権限）実機テスト・Windows ジャンクション（`Path.is_junction`）挙動・各 AI ツール実機動作確認は未実施（修正差分は未コミット・`4f9e40a` 基点）
