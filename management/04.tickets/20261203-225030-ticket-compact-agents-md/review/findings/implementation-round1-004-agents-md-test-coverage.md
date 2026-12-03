---
id: implementation-round1-004-agents-md-test-coverage
title: tests/test_user_guide.py の template/AGENTS.md 検証に品質・マーカー・全リンク検証を追加
status: done
created: 2026-12-03 23:45:06
updated: 2026-12-04 00:20:25
severity: minor
reviewer: research-subagent
---

# tests/test_user_guide.py の template/AGENTS.md 検証に品質・マーカー・全リンク検証を追加

## 対象

* 対象ファイル：`tests/test_user_guide.py`（L104–L112 `test_template_agents_md_links_exist_in_manual`）
* 比較基点：`5f2c66c`（`main`）

## 指摘内容と根拠

現行テストは `management/01.manual/` 配下へのリンクが `["management/01.manual/index.md"]` のみであることとリンク先実在を検証しているが、同一テストクラス内のユーザーガイド品質テストと比べ、`template/AGENTS.md` に対する品質チェック（`check_utf8_lf`・`check_markdown_structure`・`_find_untrailed_soft_breaks`・`FORBIDDEN_TERMS`）、`AICO:BEGIN`/`AICO:END` マーカー整合、および `management/01.manual/` 以外の誤リンク混入検出が抜けている。

* **修正提案**：`template/AGENTS.md` の文字コード・Markdown 構造・禁止語・マーカー整合、および全相対リンクが `["management/01.manual/index.md"]` のみであることの検証を追加する。

## 採否判断（人間選別）

* **採否**：採用（`in-progress`、2026-12-03 人間承認）
* **理由**：`template/AGENTS.md` の品質・マーカー整合・1 リンク集約仕様を自動テストで継続保護するため。

## 修正内容

* **修正概要**：`tests/test_user_guide.py` の `test_template_agents_md_links_exist_in_manual` に、`check_utf8_lf`・ASCII 制御文字検査・`FORBIDDEN_TERMS`・`check_markdown_structure`・`_find_untrailed_soft_breaks`・`validate_markers` / `extract_managed_block` 検証、および全相対リンクが `["management/01.manual/index.md"]` のみであることの検証を追加した。
* **差し戻し修正概要**：`tests/test_user_guide.py`（L117–L121）で `validate_markers(text)` の返り値 `(blocks, marker_errors)` を受け取り、`marker_errors == []` および `[(b.kind, b.label) for b in blocks] == [("managed", None)]` を明示検証するよう修正した。また冗長な `assertIsNotNone(managed_block)` を削除し、メソッド間空行を 1 行へ統一した。
* **関連コミット**：未コミット（作業ブランチ `feature/20261203-225030-ticket-compact-agents-md` の作業ツリーに反映済み）

## 独立再確認結果

* **判定**：差し戻し（`in-progress` 維持、独立再確認 Round 1）
* **差し戻し理由**：`tests/test_user_guide.py` L117 で `validate_markers(text)` の返り値 `(blocks, errors)` を破棄しており実質 no-op となっている（`_lib/markers.py` L30 は例外を送出しない）。また `blocks` が `[("managed", None)]` のみであることの検証が欠けており、L119 の `assertIsNotNone(managed_block)` も `extract_managed_block` の返り値型 `str`（欠落時は例外送出）と齟齬がある。
* **実行環境・未確認事項**：Linux 独立読み取り専用ワーカー（コマンド実行は親セッションで代替確認済み）。

### 再確認（2 回目・解消）

* **判定**：解消（`done`、独立再確認 Round 1・2 回目）
* **確認根拠**：`tests/test_user_guide.py`（L117–L121）で `validate_markers(text)` の返り値 `(blocks, marker_errors)` を受け取り、`marker_errors == []`・`[(b.kind, b.label) for b in blocks] == [("managed", None)]`・`extract_managed_block(text).strip()` を明示検証し、メソッド間空行も 1 行へ統一されたことを実物照合で確認。新規指摘なし。
* **実行環境・未確認事項**：Linux 独立読み取り専用ワーカー（コマンド実行は親セッションで `unittest` 40/40 OK・`doctor.py` 9/9 OK を確認済み）。
