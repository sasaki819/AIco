---
id: implementation-round1-002-lone-cr-append-fusion-and-missing-blank
title: 末尾単独 CR ファイルへのブロック追記で改行融合・連結空行欠落・往復非保持が生じる
status: done
created: 2026-12-31 22:26:38
updated: 2027-01-01 01:59:34
severity: minor
reviewer: worker-high
---

# 末尾単独 CR ファイルへのブロック追記で改行融合・連結空行欠落・往復非保持が生じる

## 対象

- 比較基点：`main`（`6151667`）
- [plan.md](../../plan.md) §1（追記境界仕様）
- `template/management/scripts/_lib/markers.py`（L315-327）
- `installer/install.py`（L701-715）
- `installer/upgrade.py`（L627-641）
- `tests/test_lib.py`（L371）
- `tests/test_lifecycle.py`（L3961-3967）

## 指摘内容と根拠

既存テキストの最終行が単独 CR（`\r`）で終わるファイル（例：`"# head\r"` や `"* text=auto\r*.png binary\r"`）へ管理ブロックを追記すると、`insert_eol` が `"\n"` と判定されるため、末尾の `"\r"` と追記した `"\n"` が結合して `"\r\n"` となる。

- **影響**：
  - 既存行の行末改行が単独 CR から CRLF へ実質変質する。
  - 既存最終行と `<!-- AICO:BEGIN -->`（または `# AICO:BEGIN`）の間の連結空行が欠落する。
  - `CLAUDE.md` で追記後に `claude` を無効化（`remove_managed_block_preserve_eol()`）しても `"# head\r\n"` となり元入力 `"# head\r"` へ戻らず、`detect_insert_eol()` の判定も `"\n"` から `"\r\n"` へ反転する。
- **実測結果**：

```text
lone_cr append: '# head\r\n<!-- AICO:BEGIN -->\n@AGENTS.md\n<!-- AICO:END -->\n'
lone_cr remove: '# head\r\n'
lone_cr roundtrip equal: False
```

- **テスト状況**：`tests/test_lib.py:371`（`lone_cr_only_eol`）および `tests/test_lifecycle.py:3961-3967`（`lone_cr` の `.gitattributes`）はこの `\r\n` 融合・連結空行欠落出力を期待値として固定している。
- **推奨修正**：
  - 追記時に `last_eol == "\r"` かつ `insert_eol == "\n"` の場合は、`existing_text + "\r" + block` のように既存末尾と同じ `\r` の完全空行 1 本を挟むことで、`\r` と `\n` の融合・連結空行欠落・往復非保持を回避する。
  - もし現状の `\r` 融合挙動を意図した仕様とする場合は、`plan.md` §1 の追記境界仕様へその旨を明記する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-01）
- **理由**：末尾単独 CR ファイルへのブロック追記で `\r` と `\n` が融合し改行変質・連結空行欠落・除去後往復非保持が生じる不具合を解消するため。

## 修正内容

- `template/management/scripts/_lib/markers.py`（`append_managed_block_preserve_eol()`）・`installer/install.py`（`_append_managed_block()`）・`installer/upgrade.py`（`_append_managed_block()`）の 3 箇所すべてを修正した。
- 既存本文末尾が完全空行でなく `last_eol == "\r"` かつ `insert_eol == "\n"` の場合に連結空行を `"\r"` として `existing_text + "\r" + block` を出力し、`\r` と `\n` の CRLF 融合・連結空行欠落・除去後往復非保持を解消した。
- [plan.md](../../plan.md) §1 の追記境界仕様へ同ルールを追記した。
- `tests/test_lib.py`（`lone_cr_only_eol` および単独 CR 追記→除去往復一致）・`tests/test_lifecycle.py`（`lone_cr` の `.gitattributes`）・`tests/test_daily_scripts.py`（`CLAUDE.md` 単独 CR 追記→無効化除去往復一致）を更新・追加した。
- 作業ブランチ未コミットであり、独立再確認後にコミット予定である。

## 独立再確認結果

- **判定**：解消（`status: done` へ更新）
- **照合・検証結果**：
  - `_lib/markers.py:332`・`installer/install.py:735`・`installer/upgrade.py:642` の 3 箇所すべてで `sep_eol = "\r" if last_eol == "\r" and insert_eol == "\n" else insert_eol` が実装されていることを確認した。
  - [plan.md](../../plan.md) §1 の追記境界仕様に同ルールが明記されていることを確認した。
  - Python 実測で `# head\r`・`# head\rline2\r`・`# head\r\nline2\r`・`# head\r   \r`・`\r# head\r`・`# head\r\r`・`# head\rbody` に対する 3 実装の一致、末尾 `\r` と `\n` の CRLF 融合解消、連結空行保持、および追記→置換／追記→除去の往復一致を確認した。
  - `tests/test_lib.py:371,379-383`・`tests/test_lifecycle.py:3990-3994`・`tests/test_daily_scripts.py:8035,8048-8052` の回帰テストが更新・追加され、計 122 件の関連テスト実行で通過した。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）環境検証、全件テストスイート一括再実行、Claude Code 実機検証（AC 2）の再実行
