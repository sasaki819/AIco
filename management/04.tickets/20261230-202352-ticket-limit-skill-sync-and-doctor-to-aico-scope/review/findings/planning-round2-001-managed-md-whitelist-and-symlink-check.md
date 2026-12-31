---
id: planning-round2-001-managed-md-whitelist-and-symlink-check
title: 管理対象 .md ホワイトリストの未規定パスと symlink 走査条件に不整合がある
status: done
created: 2026-12-30 23:18:15
updated: 2026-12-30 23:23:08
severity: minor
reviewer: worker-high
---

# 管理対象 .md ホワイトリストの未規定パスと symlink 走査条件に不整合がある

## 対象

- `management/04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/plan.md`（L41, L45-46）
- `template/management/scripts/doctor.py`（L983-989）
- `template/management/scripts/_lib/validation.py`（L228-295）
- 比較基点：`4f9e40a`（チケット配下の未コミット `plan.md` を対象）

## 指摘内容と根拠

`planning-round1-002` の修正で追加された管理対象 `.md` のホワイトリスト定義およびシンボリックリンク境界に、以下 2 点の不整合がある。

1. **未規定パス `05.runbooks/<rb>/records/index.md` の混入**：  
   `plan.md` L41 のホワイトリストに `05.runbooks/.../records/index.md` が含まれているが、現行仕様書（`01.directory-and-naming.md`・`02.records-and-templates.md`）、`detect_record_kind()`（`_lib/validation.py` L273-290）、およびリポジトリ全体（`template/`・`docs/`・`tests/`・`management/`）に `records/index.md` は存在しない（参照 0 件）。  
   実在仕様と一致するホワイトリストへ揃えるか、将来用途として含める意図があるならその根拠を明記すべきである。

2. **破損シンボリックリンク走査条件とリポジトリ内シンボリックリンク方針の未明記**：  
   `plan.md` L45 は `doctor.py` Cat 6・7 で管理対象論理パス上の破損／リポジトリ外シンボリックリンクを `ERROR` とする方針としているが、現行 `doctor.py` L983-989 の `all_md_files` 取得条件は `p.is_file()` のため破損シンボリックリンク（`is_file() == False`・`is_symlink() == True`）を取りこぼす。  
   `p.is_file() or p.is_symlink()` へ変更する要件を明記するとともに、リポジトリ内を指す管理対象論理パス上のシンボリックリンクを `doctor.py` で検査継続するか `ERROR` 扱いにするか（`_lib/markdown_links.py` の `not is_symlink()` スキップとの整合含む）を整理することが望ましい。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-30 人間承認）
- **理由**：未規定パスの削除と `doctor.py` のシンボリックリンク検知条件の統一により、管理対象 `.md` の境界仕様を実装と完全に一致させるため。

## 修正内容

- `plan.md` 第 4 節および `notes/001-impact-analysis.md` 第 2 節を更新し、未規定の `05.runbooks/.../records/index.md` を削除するとともに、`doctor.py` Cat 6・7 の走査条件を `p.is_file() or p.is_symlink()` とし、管理対象論理パス上のシンボリックリンクは破損・外部・内部を問わず通常ファイル違反（`ERROR`）とする方針を明記した（作業ツリー上・未コミット）。

## 独立再確認結果

- **判定（2026-12-30・round2 再確認）**：解消（`status: done` へ更新）
- **確認内容**：
  - `plan.md` 第 4 節（L41）から未規定の `05.runbooks/<rb>/records/index.md` が削除され、`_lib/validation.py` の `detect_record_kind()`（L240-292）が扱う全記録・一覧種別と一致することを確認した（リポジトリ内にも `records/index.md` の実在・参照がないことを確認した）。
  - `plan.md` 第 4 節（L45-46）および `notes/001-impact-analysis.md` 第 2 節（L45-47）に、`doctor.py` Cat 6・7 の走査条件を `p.is_file() or p.is_symlink()` へ変更すること、および管理対象論理パス上のシンボリックリンクは破損・リポジトリ外・リポジトリ内を問わず通常ファイル違反（`ERROR`）とし `_lib/markdown_links.py` は `not is_symlink()` な通常ファイルのみを対象とすることが明記された。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・静的実物照合）
- **未確認事項**：計画再確認のため実装・自動テスト（Linux / Windows 11）・`tools/aico doctor --strict`・AI ツール実機動作確認は未実施であり、`plan.md` および `notes/001-impact-analysis.md` はコミット前の作業ツリー差分（`4f9e40a` 基点）である。
