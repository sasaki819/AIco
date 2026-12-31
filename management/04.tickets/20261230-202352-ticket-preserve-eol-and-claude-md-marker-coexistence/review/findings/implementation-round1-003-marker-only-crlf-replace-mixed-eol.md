---
id: implementation-round1-003-marker-only-crlf-replace-mixed-eol
title: マーカー外が空の純 CRLF ファイル置換時にブロック内 LF と最終行 CRLF が混在する
status: done
created: 2026-12-31 22:26:38
updated: 2027-01-01 01:59:34
severity: minor
reviewer: worker-high
---

# マーカー外が空の純 CRLF ファイル置換時にブロック内 LF と最終行 CRLF が混在する

## 対象

- 比較基点：`main`（`6151667`）
- [plan.md](../../plan.md) §1（挿入部 EOL 決定ルール・置換境界仕様）
- `template/management/scripts/_lib/markers.py`（L330-344）
- `installer/upgrade.py`（L658-682, L729-754）

## 指摘内容と根拠

マーカー外（`before + after`）が空である純 CRLF ファイル（例：Windows の `core.autocrlf=true` 等で CRLF 化された、独自記述のない `AGENTS.md`・`.gitattributes`・`CLAUDE.md`）を置換すると、ブロック内部が LF・最終行のみ CRLF の混在改行ファイルが出力される。

- **原因**：
  - `detect_insert_eol(before + after)` は空文字入力に対し `"\n"` を返す。
  - 一方、`end_eol` は元終了マーカー行の `"\r\n"` をそのまま引き継ぐ。
  - 結果、`plan.md` §1 の 2 ルール自体は文言どおり実装されているが、両者の組合せにより 1 ファイル内で改行コードが混在する。
- **実測結果**：

```text
marker_only_crlf lib: '<!-- AICO:BEGIN -->\n@AGENTS.md\n<!-- AICO:END -->\r\n'
marker_only_crlf upg: '<!-- AICO:BEGIN -->\n@AGENTS.md\n<!-- AICO:END -->\r\n'
marker_only_crlf has mixed EOL: True
```

- **推奨修正**：
  - 置換時に `before + after` が空（または改行を含まない）で元終了行の改行コードが `\r\n` である場合は、`insert_eol` に `"\r\n"` を採用する、あるいは元ファイル全体が純 CRLF なら `\r\n` に揃える等の扱いを `plan.md` と合わせて見直す（意図的に LF 化したい場合は `end_eol` も含めたルールを明記する）。
  - 対応する場合は `tests/test_lib.py` および `tests/test_lifecycle.py` へマーカー単体 CRLF ファイルの置換テストを追加する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-01）
- **理由**：マーカー外が空の純 CRLF ファイル置換時にブロック内 LF と最終行 CRLF が混在する事象を防ぎ、改行一貫性を保つため。

## 修正内容

- `template/management/scripts/_lib/markers.py`（`replace_managed_block_preserve_eol()`）および `installer/upgrade.py`（`_replace_managed_block()`・`_upsert_hash_managed_block()`）を修正した。
- 置換時の `insert_eol` 決定を「`outside = before + after` に改行があれば `outside`、なければ元ファイル全体に対する判定」へ変更した。
- 置換後ブロックの終了マーカー行末改行を「元の `end_eol` が非空なら `insert_eol`、空（EOF 改行なし）なら `""`」へ統一し、マーカー単体純 CRLF 置換での混在改行 0 件と EOF 改行なし保持を両立した。
- [plan.md](../../plan.md) §1 の挿入部 EOL 決定ルールおよび置換境界仕様を更新した。
- `tests/test_lib.py`（マーカー単体純 CRLF 置換・`upgrade.py` ヘルパー一致検証・`end_eol` 統一仕様反映）および `tests/test_lifecycle.py`（`AGENTS.md`・`.gitattributes` のマーカー単体純 CRLF 置換テスト）を更新・追加した。
- 作業ブランチ未コミットであり、独立再確認後にコミット予定である。

## 独立再確認結果

- **判定**：解消（`status: done` へ更新）
- **照合・検証結果**：
  - `_lib/markers.py:354-356`・`installer/upgrade.py:681-683`（`_replace_managed_block`）・`installer/upgrade.py:754-756`（`_upsert_hash_managed_block`）の 3 箇所すべてで、マーカー外に改行があれば `outside`、なければ元ファイル全体で `insert_eol` を判定し、`end_eol` を元の終了行改行が非空なら `insert_eol`・空なら `""` に統一していることを確認した。
  - [plan.md](../../plan.md) §1 の挿入部 EOL 決定ルールおよび置換境界仕様が更新されていることを確認した。
  - Python 実測でマーカー単体純 CRLF・EOF 改行なし・マーカー外改行なしテキスト・マーカー外 LF＋内 CRLF・混在改行に対し、改行混在 0 件・EOF 改行なし保持・`_lib/markers.py` と `installer/upgrade.py`（HTML / `#` マーカー）の一致を確認した。
  - `tests/test_lib.py:398-434,497-525`・`tests/test_lifecycle.py:4085-4115` の回帰テストが更新・追加され、計 122 件の関連テスト実行で通過した。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）環境検証、全件テストスイート一括再実行、Claude Code 実機検証（AC 2）の再実行
