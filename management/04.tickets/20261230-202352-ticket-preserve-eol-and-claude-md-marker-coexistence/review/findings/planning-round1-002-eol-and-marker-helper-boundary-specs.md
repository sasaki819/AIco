---
id: planning-round1-002-eol-and-marker-helper-boundary-specs
title: 改行保持・マーカー操作・手書き @AGENTS.md 検出の境界条件が未定義
status: done
created: 2026-12-31 19:43:37
updated: 2026-12-31 19:54:22
severity: major
reviewer: worker-high
---

# 改行保持・マーカー操作・手書き @AGENTS.md 検出の境界条件が未定義

## 対象

- 比較基点：`main`（`6151667`）
- [plan.md](../../plan.md) §1・§2（L7-29）
- [001-impact-analysis.md](../../notes/001-impact-analysis.md) §2・§3（L22-44）
- 照合対象：`template/management/scripts/_lib/markers.py`（L49, L247-282, L306）・`_lib/agents_sync.py`（L18, L303）・`_lib/markdown_links.py`（L13）・`installer/install.py`（L521）・`installer/upgrade.py`（L626, L858）・`doctor.py`（L72）

## 指摘内容と根拠

改行コード保持アルゴリズム・マーカー操作・手書き `@AGENTS.md` 検出について、既存コードとの乖離および重要な境界条件が未定義である。

| 論点 | 現状と根拠 | 推奨修正 |
| :--- | :--- | :--- |
| **`splitlines()` による行番号ズレ** | ・`plan.md` §1 は `\r\n\|\n\|\r` のみを改行とする厳密行分割を宣言している<br>・しかし現行の `validate_markers()`（`_lib/markers.py:49`）、`validate_hash_managed_markers()`（`_lib/markers.py:306`）、`_find_h1_lines_outside_fences()`（`_lib/agents_sync.py:303`）、`install.py:521`、`upgrade.py:626` は `str.splitlines()` を使うため、`\x0b`・`\x0c`・`\x1c`〜`\x1e`・`\x85`・`\u2028`・`\u2029` を含む場合に `begin_line` / `end_line` が厳密分割と食い違う（Python 実行で確認済み） | マーカー検証・手書き `@AGENTS.md` 走査・ブロック置換／除去のすべてで同一の `\r\n\|\n\|\r` 厳密行分割ヘルパー（行本文と行末改行を対で保持）を共用する方針を `plan.md` に明記する |
| **追記・置換時の改行境界** | ・末尾追記時における空ファイル（`""`）・改行のみ・空白のみ行（`"   \n"`）・既に末尾空行が 1 本以上ある場合・単独 `\r` のみの末尾改行なしファイルに対する期待出力が未定義である<br>・置換時にマーカー行自身（`begin` / `end`）の末尾改行・インデント、および EOF 改行なしの `<!-- AICO:END -->` を保持するか補うかも未定義である | 「空／空白のみならブロック単体へ置く」「空行判定は `line == ""` か `line.strip() == ""` か」「既存末尾空行が 1 本以上ある場合は連結空行を追加しない」「置換時の `begin` / `end` 行および EOF 改行の扱い」を仕様化する |
| **除去時の連結空行と破損範囲** | ・`plan.md` §2（L27）の「中間配置なら片側」について、直前か直後かが未固定である<br>・連結空行が 2 本以上連続する場合の 1 本限定除去、空白のみ行の扱い、末尾除去後に残る最終行の改行コード保持（例：`a\r\n\r\n<!-- AICO:BEGIN -->...` → `a\r\n` か `a` か）が未定義である<br>・`CLAUDE.md` 内に `AICO:BEGIN` 以外のマーカー（`AICO:AUTO` / `AICO:OVERRIDE`）の破損だけが混在した場合の扱いも未定義である | 中間配置の除去側（例：直前 1 本固定）と連結空行の定義・残存行末の改行保持ルールを明記し、`claude` 無効時のマーカー破損判定に `validate_markers()` 全体を用いるか `managed` 限定とするかを確定する |
| **手書き `@AGENTS.md` 検出の境界** | ・`notes/001-impact-analysis.md:41` の `^[ \t]*@(?:\./)?AGENTS\.md[ \t]*$` は 4 スペース以上の Markdown インデントコードブロックも一致する<br>・複数行 HTML コメント内の単独行 `@AGENTS.md`、未閉じコードフェンスの扱い、および使用する `FENCE_RE`（`_lib/markdown_links.py:13` と `doctor.py:72` に別定義あり）が未定義である | 使用する `FENCE_RE` を `_lib/markdown_links.py` 側へ固定し、インデントコードブロック・複数行 HTML コメント・未閉じフェンスの扱いおよび厳密分割後の行末改行除去手順を明記する |

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-31）
- **理由**：厳密行分割の共通化と追記・置換・除去・手書き `@AGENTS.md` 検出の境界条件を実装前に仕様化するため。

## 修正内容

- **反映先**：[plan.md](../../plan.md) §1・§2・検証方針および [001-impact-analysis.md](../../notes/001-impact-analysis.md) §2・§3・§5（作業ブランチ未コミット、再確認後にコミット予定）。
- **厳密行分割の共用**：`_lib/markers.py` へ `split_lines_strict(text) -> list[tuple[str, str]]`（`\r\n|\n|\r` 限定）を新設し、`validate_markers()`・`validate_hash_managed_markers()`・`find_forbidden_marker_lines()`・`_find_h1_lines_outside_fences()`・手書き `@AGENTS.md` 走査・追記／置換／除去で共用する方針を明記した。
- **追記・置換・除去境界**：空／空白のみ時のブロック単体化、完全空行 `line_body == ""` 判定、空白のみ行保持、既存末尾空行 1 本以上時の非挿入、単独 `\r` 最終行改行なし時の元行非改変＋挿入部 EOL 補完、置換時の `before` / `after` 無改変と元 `end` 行末尾改行引き継ぎ、除去時の末尾／先頭／中間（直前最大 1 本優先・なければ直後最大 1 本）ルール・連続空行 1 本限定・残存 EOL 保持、および `claude` 無効時の `validate_markers()` 全体対象判定を確定した。
- **手書き `@AGENTS.md` 検出境界**：`_lib/markdown_links.py:13` の `FENCE_RE` 共用（未閉じフェンス EOF まで除外）・単一／複数行 HTML コメント `<!-- ... -->` 除外・`^[ ]{0,3}@(?:\./)?AGENTS\.md[ \t]*$` による 4 スペース以上およびタブ除外を明記した。

## 独立再確認結果

- **判定**：解消（`done`・2026-12-31）
- **照合結果**：
  - [plan.md](../../plan.md) §1 に `_lib/markers.py` への `split_lines_strict()`（`\r\n|\n|\r` 限定）新設と、`validate_markers()`・`validate_hash_managed_markers()`・`find_forbidden_marker_lines()`・`_find_h1_lines_outside_fences()`・手書き `@AGENTS.md` 走査・追記／置換／除去での共用方針が明記されている。
  - 追記境界（空／空白のみ時のブロック単体化、完全空行 `line_body == ""` 判定、空白のみ行保持、既存末尾空行 1 本以上時の非挿入、単独 `\r` 最終行改行なし時の元行非改変＋`insert_eol` 補完）、置換境界（`before` / `after` 1 バイト無改変、`begin`・内側・`end` の `insert_eol` 結合、元 `end` 行末尾改行引継ぎ）、および除去境界（`validate_markers()` 全体対象、末尾／先頭／中間［直前優先・なければ直後］の最大 1 本除去、連続空行 1 本限定、残存 EOL 保持）が決定的に仕様化されている。
  - 手書き `@AGENTS.md` 検出境界として、`_lib/markdown_links.py:13` の `FENCE_RE` 共用（未閉じフェンスは EOF まで除外）、単一／複数行 HTML コメント除外、および `^[ ]{0,3}@(?:\./)?AGENTS\.md[ \t]*$`（4 スペース以上・タブ始まり除外）が明記されている。
  - 補足（実装時確認で可）：`_lib/markers.py:299`（`extract_managed_block`）にも既存の `splitlines()` が残るため、必要に応じ `split_lines_strict()` へ揃えるか実装時に確認する。
- **実行環境**：Linux `7.0.0-56-generic` (`x86_64`) / Python `3.14.4` / uv `0.13.8` (`x86_64-unknown-linux-gnu`) / 比較基点 `main` (`6151667`)
- **未確認事項**：未実装段階のため単体・境界テスト実行および `installer/` ヘルパーとの一致検証は未実施である。
