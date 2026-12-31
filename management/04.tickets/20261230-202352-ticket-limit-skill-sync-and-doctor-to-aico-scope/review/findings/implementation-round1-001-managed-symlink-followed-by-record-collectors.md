---
id: implementation-round1-001-managed-symlink-followed-by-record-collectors
title: collect_records と collect_review_findings が管理対象シンボリックリンクを追跡読込している
status: done
created: 2026-12-31 01:02:03
updated: 2026-12-31 02:03:20
severity: major
reviewer: worker-high
---

# collect_records と collect_review_findings が管理対象シンボリックリンクを追跡読込している

## 対象

- `template/management/scripts/_lib/validation.py`（L691-702, L728-785, L856-876）
- `template/management/scripts/doctor.py`（L887, L1007-1015, L1050-1071, L1098-1104, L1115）
- 比較基点：`4f9e40a`（作業ツリー上の未コミット差分を対象）

## 指摘内容と根拠

`plan.md` 第 4 節および `docs/03.spec/07.scripts.md`（Category 6）では、管理対象論理パス上のシンボリックリンクを「破損・リポジトリ外・リポジトリ内を問わず通常ファイル違反（`ERROR`）」として報告し、任意領域およびシンボリックリンク先へ干渉しない方針である。  
しかし、`collect_records()`（`_lib/validation.py` L728-785）および `collect_review_findings()`（L856-876）にはディレクトリ・`.md` エントリの `is_symlink()` ガードがなく、`_load_record_info()`（L696）が `md_path.resolve()` を `RecordInfo.path` へ格納する。

この結果、`doctor.py` の `relative_to(mgmt_resolved)` フィルタ（L1011-1015, L1067-1071）は `management/` 外を指すリンクしか除外できず、以下の不具合が生じる。

- **`management/` 内任意領域を指すリンクでの誤検知と汚染**：`doctor.py` L1050-1053 の `notes_dir` には `not notes_dir.is_symlink()` および `if np.is_symlink(): continue` があるが、主記録とレビュー指摘にはない。  
  管理対象論理パス上のシンボリックリンクが `artifacts/` 等の任意領域ファイルを指すと、任意領域ファイルの frontmatter 検査エラーが誤報告され、`by_id` / `active_branches` も汚染される。
- **リポジトリ外ファイルの追跡読込**：管理対象論理パス上のシンボリックリンクがリポジトリ外ファイルを指す場合でも、`collect_records()` が `read_frontmatter()` でリンク先を読み込む。

最小再現（Linux 一時ディレクトリ・`doctor.py --all-checks --json`）：

- `management/02.discussions/20261201-000000-discussion-sym.md` → `../04.tickets/t1/artifacts/sample.md` としたところ、リンク違反に加えて非対象である `artifacts/sample.md` の `id` 不一致・書式エラー 2 件が出力された。
- `review/findings/implementation-round1-001-link.md` → `../../artifacts/f.md` としたところ、同様に `artifacts/f.md` の `id` 不一致・書式エラー 2 件が出力された。
- `04.tickets/20261201-000000-ticket-ext/index.md` → リポジトリ外 `index.md` としたところ、`collect_records()` がリポジトリ外ファイルを読み込んで `RecordInfo` を返却した。

推奨修正：

- `collect_records()` および `collect_review_findings()` でディレクトリ・`.md` ファイルに `not is_symlink()` ガードを入れる（または `doctor.py` 専用の収集オプションを設ける）。
- シンボリックリンクにより主記録・指摘が読込不可として扱われた場合に相互参照や一覧鮮度を誤判定しないよう、`doctor.py` 側で `refs_skipped` / `index_inputs_unreadable` に反映するか、`symlink_md_rels` との整合を保つこと。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-31 人間承認）
- **理由**：管理対象論理パス上のシンボリックリンク経由で任意領域・リポジトリ外を追跡読込し誤検知・汚染を起こす重大な不具合であるため修正する。

## 修正内容

- `template/management/scripts/_lib/validation.py` の `collect_records()` および `collect_review_findings()` に `is_symlink()` ガードを追加し、走査するディレクトリ・記録フォルダ・`.md` ファイル上のシンボリックリンクを追跡読込しないよう修正した。
- `template/management/scripts/doctor.py` で管理対象論理パス上のシンボリックリンクを種別ごとに集計し、主記録シンボリックリンク時は `refs_skipped`・`index_inputs_unreadable`、レビュー指摘または一覧シンボリックリンク時は `index_inputs_unreadable` を有効化して、相互参照および一覧鮮度の誤判定を防止した。
- チケットおよび Runbook 実施記録の `index.md` がシンボリックリンクで `collect_records()` から除外された場合も、親フォルダが通常ディレクトリであれば `record_folders` に補完して配下ファイル検査を継続するよう調整した。
- 関連コミット：未コミット（作業ツリー上の修正、`implementation-round1-001` 対応）

## 独立再確認結果

- **判定**：解消（`status: done`、2026-12-31 再確認）
- **確認内容**：
  - `template/management/scripts/_lib/validation.py` の `collect_records()`（L705-810）および `collect_review_findings()`（L870-908）において、走査対象のディレクトリ・記録フォルダ・`.md` ファイルに `not is_symlink()` ガードが適用されていることを実物照合で確認した。
  - `template/management/scripts/doctor.py`（L910-956, L1135-1139, L1349-1354）で `symlink_kinds` に応じて `refs_skipped`・`index_inputs_unreadable` が有効化され、チケットおよび Runbook 実施記録の `index.md` がシンボリックリンクでも通常ディレクトリ親を `record_folders` へ補完して配下検査を継続することを確認した。
  - 最小再現（`collect_records` / `collect_review_findings` 除外・`review/index.md` symlink・`index.md` symlink＋`notes/001-bad.md` 検査）および関連単体テスト（`test_doctor_managed_symlinks_pointing_to_arbitrary_and_external_targets_with_skip` ほか）の通過を確認した。
- **備考（別件の新規指摘）**：`folder / "review"` ディレクトリ自体がシンボリックリンクの場合に、`doctor.py` Category 5 と `_lib/indexes.py` `check_index_freshness()` が追跡読込する別問題を確認したため、次ラウンドの新規指摘として別途登録した。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・実物照合＋最小再現＋関連単体テスト 79 件通過）
- **未確認事項**：全自動テストスイート・Windows 11（管理者／通常権限）実機テスト・Windows ジャンクション（`Path.is_junction`）挙動・`tools/aico doctor --strict`・各 AI ツール実機動作確認は未実施（修正差分は未コミット・`4f9e40a` 基点）
