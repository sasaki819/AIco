---
id: planning-round1-002-managed-md-logical-path-and-symlink-guard
title: 管理対象 .md 判定で detect_record_kind の resolve() 依存により任意領域 symlink を防げない
status: done
created: 2026-12-30 22:44:49
updated: 2026-12-30 23:18:14
severity: major
reviewer: worker-high
---

# 管理対象 .md 判定で detect_record_kind の resolve() 依存により任意領域 symlink を防げない

## 対象

<!-- 対象ファイル・行範囲・比較基点を記載する -->

- `management/04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/plan.md`（L29-31）
- `management/04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/notes/001-impact-analysis.md`（L25, L47-49）
- `template/management/scripts/_lib/validation.py`（L228-235）
- `template/management/scripts/doctor.py`（L979-988, L1337-1348）
- `template/management/scripts/_lib/markdown_links.py`（L257-266）
- 比較基点：`4f9e40a`（チケット配下の未コミット `plan.md` および `notes/001-impact-analysis.md` を対象）

## 指摘内容と根拠

<!-- 問題点と仕様・実物に基づく根拠を記載する -->

`plan.md` L29 は「`custom/` 配下は `resolve()` 前の論理パスで先行除外したうえで、`detect_record_kind() != "other"` の全記録・一覧および `01.manual/**/*.md`、さらに Category 6 のみ `templates/**/*.md`」を管理対象 `.md` と定義している。  
しかし、現行 `detect_record_kind()`（`_lib/validation.py` L230）は先頭で `file_path.resolve().relative_to(management_root.resolve())` を実行しており、論理パスではなく解決後パスで分類している。

そのため、`custom/` 以外の任意領域（例：`management/04.tickets/<ticket>/artifacts/sym.md` や Runbook 実施記録の添付物）に管理記録（例：`management/02.discussions/<id>.md`）を指すシンボリックリンクが置かれた場合、以下の不整合が生じる。

- `custom/` の先行除外をすり抜け、`detect_record_kind()` が `"discussion"` 等の管理種別を返す。
- `doctor.py` Category 6・7 が任意領域内のシンボリックリンクを管理記録として検査し、非干渉方針に反する。
- `_lib/markdown_links.py` の `plan_link_rewrites_for_move()`（L257-266）は `md_abs = md.resolve()` で実体を処理するため、同じ実体に対して `LinkRewritePlan` を重複生成し得る。
- `01.manual/` 等にリポジトリ外を指すシンボリックリンクがある場合の境界（除外するかエラー停止するか）も未規定である。

新設する管理対象 `.md` 判定ヘルパーは `custom/` だけでなく全体を通して `resolve()` 前の論理相対パスで分類する設計とし、任意領域および管理対象内のシンボリックリンクの扱いを計画へ明記すべきである。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-30 人間承認）
- **理由**：`resolve()` 前の論理相対パスで全体分類しないと任意領域シンボリックリンクがすり抜けるため、管理対象 `.md` 判定ヘルパーの仕様へ明記する。

## 修正内容

- `plan.md` 第 4 節・ステップ 3 および `notes/001-impact-analysis.md` 第 1・2 節を更新し、`resolve()` 前の論理相対パスのみで分類する新ヘルパーのホワイトリスト定義、任意領域シンボリックリンクの完全無視、管理対象論理パス上の破損／外部シンボリックリンク検知、`archive_record.py` の `not is_symlink()` 通常ファイル限定を明記した（作業ツリー上・未コミット）。

## 独立再確認結果

- **判定**：解消（`status: done`、2026-12-30）
- **確認結果**：
  - `plan.md` 第 4 節・ステップ 3 および `notes/001-impact-analysis.md` 第 1・2 節で、`resolve()` 前の論理相対パスのみで分類する新ヘルパー（`classify_managed_markdown` / `is_managed_markdown`）を `_lib/validation.py` へ新設する方針が明記されている。
  - 任意領域（`artifacts/**`・Runbook 添付物・`custom/**`・その他任意配置 `.md`）はシンボリックリンクを含め完全に非対象とし、`doctor.py` Cat 6・7 では管理対象論理パス上の破損／リポジトリ外シンボリックリンクを `ERROR` とする境界が明記されている。
  - `_lib/markdown_links.py`（`plan_link_rewrites_for_move` L241-326）は管理対象論理パス上の `not is_symlink()` な通常ファイルのみを走査・書換対象とし、管理対象 `.md` の非 UTF-8 は fail-closed 停止、任意領域内相対リンクは非追従とするトレードオフが明記されている。
  - なお、修正で追加されたホワイトリスト記述と `doctor.py` 走査条件に関する軽微な不整合は、新規指摘 `planning-round2-001` として分離登録する。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・静的実物照合）
- **未確認事項**：計画再確認のため実装・自動テスト（Linux / Windows 11）・`tools/aico doctor --strict`・AI ツール実機動作確認は未実施。`plan.md` および `notes/001-impact-analysis.md` はコミット前の作業ツリー差分（`4f9e40a` 基点）。
