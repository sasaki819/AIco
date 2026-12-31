---
id: planning-round1-005-notes-self-contradiction-and-line-numbers
title: 調査メモの §1・§6 矛盾、updated 未更新、および実物行番号の誤記
status: done
created: 2026-12-31 19:43:37
updated: 2026-12-31 19:56:00
severity: minor
reviewer: worker-high
---

# 調査メモの §1・§6 矛盾、updated 未更新、および実物行番号の誤記

## 対象

- 比較基点：`main`（`6151667`）
- [001-impact-analysis.md](../../notes/001-impact-analysis.md) frontmatter・§1〜§6（L1-81）

## 指摘内容と根拠

調査メモ内に実機検証状況の自己矛盾・frontmatter 日時未更新・コマンド記載差異および実物行番号の誤記が混在しており、実装担当者の参照時に誤認を招く。

### 1. §1 と §6 の矛盾および `updated` 未更新

- §1（L15-19）に「週間上限により終了コード `1` となり未確認である。18:00 のリセット後…で実機確認を実施し、結果を本チケットへ記録する必要がある」が残存したまま、§6（L67-76）に「2026-12-31 18:06 JST に検証済み」が追記されている。
- frontmatter の `updated`（L5）が `2026-12-31 15:03:24` のまま未更新である。
- §1（L18）は `--model haiku` 指定と記載しているが、§6（L69）の検証コマンド表記には `--model haiku` が記載されておらず、実際に検証したモデル条件が不一致になっている。

### 2. 実物行番号の誤記一覧

| 対象ファイル | `notes` 内の記載 | 実物の行番号 | 備考 |
| :--- | :--- | :--- | :--- |
| `installer/install.py` | L681（`read_text`）・L658（BOM 拒否） | L688（`read_text`）・L666（BOM 拒否） | L681 は `.gitattributes` 種別エラー文言行である |
| `template/management/scripts/_lib/markers.py` | L255-282 | L247-278（`_replace_block`）・L282（`replace_managed_block`） | 関数開始行が 8 行ズレている |
| `template/management/scripts/_lib/agents_sync.py` | L28, L43-50, L330-333, L1078-1102, L1204-1212（BOM 拒否 L333） | L27, L40-49, L326-329, L1077-1102, L1204-1211（BOM 拒否 L329） | 全体に 1〜4 行ズレている |
| `template/management/scripts/doctor.py` | L674（BOM 拒否） | L635 | L674 は禁止スクリプト拡張子検査行である |
| `docs/03.spec/01.directory-and-naming.md` | L119（範囲外の保全） | L126 | L119 は `# AICO:BEGIN` の表行である |
| `docs/03.spec/05.agent-config.md` | L77（`CLAUDE.md` 無効化） | L83 | L77 は表の `copilot` 行である |

推奨修正として、§1 を「§6 で検証完了」の要約へ整理して `updated` を更新し、§6 に実際に使用した `--model` 指定有無を明記するとともに、上表の実物行番号へ統一する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-31）
- **理由**：調査メモの §1・§6 矛盾、`updated`、コマンド表記および実物行番号を正確に整えるため。

## 修正内容

- **反映先**：[001-impact-analysis.md](../../notes/001-impact-analysis.md) frontmatter・§1〜§6（作業ブランチ未コミット、再確認後にコミット予定）。
- **§1・§6 整合と `updated` 更新**：§1 を §6 検証完了に合わせた要約へ整理し、矛盾していた未確認記述と `--model haiku` 表記を除去して §6 へ既定モデル実行（`--model` 未指定）を明記し、frontmatter `updated` を `2026-12-31 19:51:00` へ更新した。
- **実物行番号の全面照合修正**：指摘された 6 ファイル（`installer/install.py`・`markers.py`・`agents_sync.py`・`doctor.py`・`01.directory-and-naming.md`・`05.agent-config.md`）および §4・§5 の参照行番号を実物コード・文書と照合して正確な行番号へ修正した。
- **差し戻し対応（2026-12-31）**：§2 表の `installer/install.py`（`L644` → `L649`）・`_lib/markers.py`（`L194` → `L195`）・`installer/upgrade.py`（`L665-680` → `L665-682`）・`_lib/agents_sync.py`（`L1077-1102, L1204-1211` → `L1077-1104, L1204-1212`）および §3 表の `install.py:644-654`（→ `645-660`）を実物照合して修正し、`updated` を `2026-12-31 19:55:00` へ更新した。

## 独立再確認結果

- **判定**：差し戻し（`in-progress` 継続・2026-12-31）
- **解消確認済み**：
  - [001-impact-analysis.md](../../notes/001-impact-analysis.md) §1 と §6 の矛盾（未確認記述・`--model haiku` 表記除去、既定モデル実行の明記）および frontmatter `updated`（`2026-12-31 19:51:00`）の更新を確認した。
  - 前回指摘 6 箇所（`installer/install.py:666, 688`・`_lib/markers.py:247-279, 282`・`_lib/agents_sync.py:27, 40-49, 326-329, 1077-1102, 1204-1211`・`doctor.py:635`・`01.directory-and-naming.md:126`・`05.agent-config.md:83`）および §4・§5 の行番号は実物と一致することを確認した。
  - `FORBIDDEN_TERMS`・BOM・CRLF 混入がないことも確認した。
- **差し戻し理由（同メモ §2 の行番号誤記 2 件の修正漏れ）**：
  - `notes/001-impact-analysis.md` §2 表の `installer/install.py` 行に `L644` と残存しているが、実物の `L644` は空行であり、`agents_dst.read_text(encoding="utf-8")` は **`L649`**（`agents_dst.is_file()` は `L646`）である。
  - `notes/001-impact-analysis.md` §2 表の `template/management/scripts/_lib/markers.py` 行に `L194` とあるが、実物の `L194` は docstring 閉じ `"""` であり、`norm = override_body.replace(...)` は **`L195`**（関数全体は `L191-203`）である。
  - （参考・併せて修正推奨）：`installer/upgrade.py` の `_upsert_hash_managed_block` 全体は `L665-682`（現表記 `L665-680`）、`_lib/agents_sync.py` の `CLAUDE.md` 分岐全体は `L1077-1104`（現表記 `L1077-1102`）・書込ループ全体は `L1204-1212`（現表記 `L1204-1211`）である。
- **実行環境**：Linux `7.0.0-56-generic` (`x86_64`) / Python `3.14.4` / uv `0.13.8` (`x86_64-unknown-linux-gnu`) / 比較基点 `main` (`6151667`)
- **未確認事項**：Claude Code 実機検証（AC 2）の再実行は未実施である（既存の `2026-12-31 18:06 JST` 記録の記載整合のみ照合した）。

### 2 回目再確認（2026-12-31）

- **判定**：解消（`done`・2026-12-31）
- **確認内容**：
  - [001-impact-analysis.md](../../notes/001-impact-analysis.md) §2・§3 で修正された全行番号（`installer/install.py:649, 645-660`・`installer/upgrade.py:665-682`・`template/management/scripts/_lib/markers.py:195`・`template/management/scripts/_lib/agents_sync.py:1077-1104, 1204-1212`）が実物コードと一致することを確認した。
  - frontmatter の `updated`（`2026-12-31 19:55:00`）が更新され、禁止語・BOM・CRLF の混入がないことも確認した。
- **実行環境**：Linux `7.0.0-56-generic` (`x86_64`) / Python `3.14.4` / uv `0.13.8` (`x86_64-unknown-linux-gnu`) / 比較基点 `main` (`6151667`)
- **未確認事項**：Claude Code 実機検証（AC 2）の再実行および自動テスト全件実行は未実施である。
