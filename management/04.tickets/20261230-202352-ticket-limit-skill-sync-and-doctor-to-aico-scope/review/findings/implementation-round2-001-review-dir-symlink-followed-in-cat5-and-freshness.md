---
id: implementation-round2-001-review-dir-symlink-followed-in-cat5-and-freshness
title: review/ ディレクトリ自体がシンボリックリンクの場合に doctor.py と check_index_freshness が追跡読込している
status: done
created: 2026-12-31 02:03:20
updated: 2026-12-31 09:02:00
severity: major
reviewer: worker-high
---

# review/ ディレクトリ自体がシンボリックリンクの場合に doctor.py と check_index_freshness が追跡読込している

## 対象

- `template/management/scripts/doctor.py`（L950-956）
- `template/management/scripts/_lib/indexes.py`（L586-596）
- 比較基点：`4f9e40a`（作業ツリー上の未コミット差分を対象）

## 指摘内容と根拠

`implementation-round1-001` の修正により、`collect_records()`・`collect_review_findings()` ではディレクトリおよび `.md` ファイル上のシンボリックリンク追跡読込が防止された。  
一方で、チケットまたは Runbook 実施記録の `review/` ディレクトリ自体がシンボリックリンクである場合に、以下の 2 箇所が `review/` の `is_symlink()` を確認せず追跡読込する。

1. **`doctor.py` Category 5（L950-956）**：  
   `rev_idx = folder / "review" / "index.md"` に対して `rev_idx.is_symlink()` のみを確認し、`(folder / "review").is_symlink()` を確認していない。  
   そのため、`review/` が任意領域（例：`artifacts/rev_dir/`）を指すシンボリックリンクである場合、リンク先の `index.md` を追跡読込し、`artifacts/rev_dir/index.md: findings マーカーがありません` 等の誤エラーを報告する。
2. **`_lib/indexes.py` の `check_index_freshness()`（L586-596）**：  
   `rev_idx = t.container_path / "review" / "index.md"` に対して `rev_idx.is_file()` のみを確認し、`(t.container_path / "review").is_symlink()` を確認していない。  
   そのため、通常チケットの `review/` がシンボリックリンクである場合、`一覧鮮度チェックに失敗しました: 対象マーカーが見つかりません: AICO:AUTO:BEGIN:findings` で失敗する。

最小再現（Linux 一時ディレクトリ・`doctor.py --all-checks --json`）：

- Case A：`04.tickets/20261202-000000-ticket-t2/index.md` → リポジトリ外、`t2/review` → `t1/artifacts/rev_dir`（マーカーなしの `index.md` を配置）としたところ、`collect_records` / `collect_review_findings` は追跡しなかったが、Category 5 が `[ERROR] (マーカー整合) management/04.tickets/.../artifacts/rev_dir/index.md: findings マーカーがありません` を出力した。
- Case C：通常チケット `t1` の `t1/review` → `t1/artifacts/rev_dir` としたところ、Category 5 の誤エラーに加えて Category 7 が `[ERROR] (一覧鮮度・リンク・Markdown構造) 一覧鮮度チェックに失敗しました: 対象マーカーが見つかりません: AICO:AUTO:BEGIN:findings` を出力した。

推奨修正：

- `doctor.py` Category 5 の `rev_idx` 検査前に `(folder / "review").is_symlink()` ガードを追加し、シンボリックリンク時は追跡読込をスキップして `unread_marked` 相当の扱い（または `review/` ディレクトリ自体に対するシンボリックリンク違反の検知要否の明確化）を行うこと。
- `_lib/indexes.py` の `check_index_freshness()` で `(t.container_path / "review").is_symlink()` および `rev_idx.is_symlink()` を除外し、任意領域の追跡読込・例外停止を防ぐこと。
- 再発防止として、チケットの `review/` ディレクトリ自体がシンボリックリンクの境界テストを追加すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-31 人間承認）
- **理由**：`review/` ディレクトリ自体がシンボリックリンクの場合に任意領域を追跡読込して誤検知・鮮度チェック失敗を起こす不具合を解消するため。

## 修正内容

- `template/management/scripts/doctor.py` の Category 5 で `rev_idx = rev_dir / "index.md"` の検査前に `rev_dir.is_symlink()` を確認し、シンボリックリンク時は追跡読込をスキップして `unread_marked` へ記録するように修正した。
- `template/management/scripts/doctor.py` に `_find_managed_symlink_dirs()` を追加し、Category 6 で `review/`・`review/findings/`・`notes/`・記録フォルダ・区分ディレクトリ等の管理対象ディレクトリ自体がシンボリックリンクである場合を `ERROR` として検知するようにした。
- 管理対象ディレクトリ（`review/`・`review/findings/`・`record_dir`）のシンボリックリンク検知結果を `has_symlink_review_dir` および `refs_skipped` 経由で Category 7 の `index_inputs_unreadable` へ反映し、鮮度チェック誤判定を防止した。
- `template/management/scripts/_lib/indexes.py` の `rebuild_indexes()`（`_sync_review_index()`）および `check_index_freshness()` で `review/` ディレクトリと `review/index.md` の `is_symlink()` を除外し、チケットおよび Runbook 実施記録の双方で任意領域の追跡読込・マーカー不在例外を防ぐように修正した。
- `tests/test_daily_scripts.py` に `test_doctor_and_freshness_ignore_symlinked_review_dir_with_skip` を追加し、通常チケット・`index.md` シンボリックリンク併用チケット・Runbook 実施記録・`notes/`・`review/findings/` の各ケースおよび `check_index_freshness()` 直接呼出を検証した（未コミット）。

## 独立再確認結果

- **判定**：解消確認（`done`、2026-12-31 実施）
- **確認結果**：
  - `template/management/scripts/doctor.py` Category 5 で `rev_dir.is_symlink() or rev_idx.is_symlink()` を確認し、追跡読込せず `unread_marked.append(rev_idx)` とする実装を確認した。
  - `doctor.py` Category 6 に `_find_managed_symlink_dirs()` が追加され、`review/`・`review/findings/`・`notes/`・記録フォルダ・区分ディレクトリ等のシンボリックリンクが `ERROR` 検知され、`has_symlink_review_dir` と `refs_skipped` を介して Category 7 の `index_inputs_unreadable` へ反映されることを確認した。
  - `template/management/scripts/_lib/indexes.py` の `rebuild_indexes()`（`_sync_review_index()`）および `check_index_freshness()` の双方で `rev_dir.is_symlink()` と `rev_idx.is_symlink()` を除外し、追跡読込・例外停止を防ぐ実装を確認した。
  - `tests/test_daily_scripts.py` の `test_doctor_and_freshness_ignore_symlinked_review_dir_with_skip` を含む symlink 系 4 件および `TestDoctorUnreadableFiles`・`TestDoctorIntegrationPolicy` 計 14 件の単体テスト通過を確認した。
  - Linux 一時ディレクトリでの追加最小再現（破損 `review/` symlink、通常ファイル指し `review/` symlink、`review/findings/` symlink、アーカイブ済みチケット `review/` symlink）でも、任意領域追跡読込・誤エラーなし、Category 5 の `読み込めないファイルを除き、` 表示、Category 6 の symlink `ERROR`、Category 7 の鮮度スキップ表示を確認した。
  - なお、今回追加された管理対象ディレクトリシンボリックリンク検知・スキップ仕様が `docs/03.spec/07.scripts.md` Category 6 に未記載である点を別指摘（`implementation-round3-001`）として起票した。
  - 補足（軽微所見・起票対象外）：`_is_dir_or_non_md_symlink()` は実在する通常ファイルを指すディレクトリ位置の symlink を対象外とするが、`review/`・`review/findings/`・`notes/`・区分ルートは直接 `is_symlink()` で検知し、`collect_records()` も追跡読込しない。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・実物照合＋最小再現＋関連単体テスト 18 件通過）
- **未確認事項**：全自動テストスイート・Windows 11（管理者／通常権限）実機テスト・Windows ジャンクション（`Path.is_junction`）挙動・`tools/aico doctor --strict`・各 AI ツール実機動作確認は未実施（修正差分は未コミット・`4f9e40a` 基点）。
