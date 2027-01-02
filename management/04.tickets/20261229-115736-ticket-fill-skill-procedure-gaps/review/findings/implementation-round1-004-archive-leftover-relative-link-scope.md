---
id: implementation-round1-004-archive-leftover-relative-link-scope
title: aico-archive（#17）の ../ 一律付与表現が同一記録内リンクを壊すおそれ
status: done
created: 2027-01-01 23:27:55
updated: 2027-01-02 01:45:54
severity: minor
reviewer: worker-high
---

# aico-archive（#17）の ../ 一律付与表現が同一記録内リンクを壊すおそれ

## 対象

- **対象ファイル**：`template/management/templates/optional-skills/aico-archive.md:56`、`docs/03.spec/06.skills.md:231`（参考：`tests/test_daily_scripts.py:8549`）
- **比較基点**：`1eac0d5 (+uncommitted)`

## 指摘内容と根拠

`#17`（別ブランチが元フォルダに新しい下位フォルダを追加した場合の手動直し方）で、管理対象 `.md` のリンク補正について「リンク先へ `../` を 1 つ加えて補正する」と一律付与のように書かれている。

- `notes/` 配下の Markdown 等には、対象記録の外（例：`../../../02.discussions/...`）だけでなく、同じ記録内（例：`../index.md` や同じ `artifacts/` 内）を指す相対リンクが含まれる場合がある。
- 同じ記録内のファイルも一緒に `archived/` へ移動しているため、同一記録内リンクへ `../` を加えるとリンク先が存在しなくなり、`doctor.py` で `ERROR` となる。
- 実物の `archive_record.py` が使う `markdown_links.py:296-309`（`plan_link_rewrites_for_move`）でも、`is_moved and not target_is_moved`（対象記録の外を指すリンク）のみを書き換えており、同一記録内リンクは保持している。
- なお、`tests/test_daily_scripts.py:8549`（`test_archive_moves_leftover_subfolders_after_other_branch_merge`）も外部リンク（`02.discussions/`）のみを検証しており、同一記録内リンクの保持は検証されていない。

| 根拠箇所 | 確認した事実 |
| :--- | :--- |
| `template/management/templates/optional-skills/aico-archive.md:56` | 「管理対象の `.md`［`notes/` 等］に含まれる相対リンクにはリンク先へ `../` を 1 つ加えて補正する」と記載している |
| `docs/03.spec/06.skills.md:231` | 「管理対象 `.md` の移動時はリンク先へ `../` を1つ加えて補正する」と記載している |
| `template/management/scripts/_lib/markdown_links.py:296-309` | 移動対象外を指すリンク（`is_moved and not target_is_moved`）のみを書き換え、同一記録内リンクは維持する |

**推奨修正**：

- `aico-archive.md:56` と `06.skills.md:231` の補正対象を「対象記録の外を指す相対リンクにのみ `../` を 1 つ加える（同一記録内を指すリンクは変更しない）」と限定する（既存 L53 も同趣旨だが今回の変更範囲は L56・L231 優先で揃える）。
- あわせて、`test_archive_moves_leftover_subfolders_after_other_branch_merge` の `notes/` に同一記録内リンク（例：`../index.md`）を 1 本追加して保持を確認することが望ましい。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-02）
- **理由**：`#17` の `../` 補正を対象記録の外を指す相対リンクへ限定して同一記録内リンク破損を防ぎ、テストへも同一記録内リンク保持検証を追加するため。

## 修正内容

- **変更対象**：`template/management/templates/optional-skills/aico-archive.md`、`docs/03.spec/06.skills.md`、`tests/test_daily_scripts.py`、`tests/test_user_guide.py`
- **修正概要**：`aico-archive.md` および `06.skills.md` における残存下位フォルダ移設時の `../` 補正を「対象記録の外を指す相対リンクにのみ `../` を 1 つ加え、同一記録内を指すリンクは変更しない」表現へ限定した。
- **テストと検査の追加**：`test_archive_moves_leftover_subfolders_after_other_branch_merge` の `notes/` へ同一記録内リンク（`../index.md`）を追加して移設後も不変かつ `doctor --strict` が通ることを検証し、`test_user_guide.py` の `SHARED_RULES` と `#17` 検査を同期更新した。
- **コミット状態**：作業ブランチ未コミット（独立再確認後にコミット予定）。

## 独立再確認結果

- **判定**：解消（`status: done`・2027-01-02）
- **確認内容**：
  - `template/management/templates/optional-skills/aico-archive.md:56` および `docs/03.spec/06.skills.md:231` で、残存下位フォルダ移設時の `../` 補正が「対象記録の外を指す相対リンクにのみ `../` を 1 つ（1つ）加え、同一記録内を指すリンクは変更しない」表現へ限定され、`markdown_links.py:296-309` の実仕様と一致することを確認した。
  - `tests/test_daily_scripts.py:8567-8592` に同一記録内リンク（`../index.md`）の不変検証と `self._assert_clean_after_merge(repo)`（`doctor --strict` 含む）が追加されていることを確認した。
  - `python3 -m unittest tests/test_user_guide.py -v`（31 件）および `test_archive_moves_leftover_subfolders_after_other_branch_merge` が通過することを確認した。
- **実行環境**：Linux / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）での検証・全件テストスイート再実行（親側で並列実施中）
