---
id: planning-round1-003-install-upgrade-bom-and-prevalidation-gaps
title: install.py・upgrade.py の BOM 契約・symlink 事前検証・fs.py 仕様が不整合
status: done
created: 2026-12-31 19:43:37
updated: 2026-12-31 19:54:22
severity: major
reviewer: worker-high
---

# install.py・upgrade.py の BOM 契約・symlink 事前検証・fs.py 仕様が不整合

## 対象

- 比較基点：`main`（`6151667`）
- [plan.md](../../plan.md) §1・§3（L7-12, L32-37）
- [001-impact-analysis.md](../../notes/001-impact-analysis.md) §2・§3・§5（L22-44, L59-61）
- 照合対象：`installer/install.py`（L442-452, L641-695, L784-808）・`installer/upgrade.py`（L517-527, L612-621, L665-680, L858-955, L1372-1402, L1473）・`template/management/scripts/_lib/fs.py`（L48-89）・`doctor.py`（L955-961）・`tests/test_lifecycle.py`（L224-237, L3791-3797）

## 指摘内容と根拠

`AGENTS.md` の BOM 保持ルール、`CLAUDE.md` の symlink／ディレクトリ事前検証、および `_lib/fs.py` の `preserve_eol` 契約が現行実装・既存テストと整合していない。

| 論点 | 現状と根拠 | 推奨修正 |
| :--- | :--- | :--- |
| **`AGENTS.md` BOM 契約と `fs.py` 仕様** | ・既存実装とテストは `AGENTS.md` について `reject_bom=False` でマーカー前本文付き BOM を保持許容し（`install.py:642-656`, `upgrade.py:1384-1387`, `doctor.py:955-961`, `tests/test_lifecycle.py:224-237, 3791-3797`）、`.gitattributes` と `CLAUDE.md` は一律 `reject_bom=True` としている<br>・`plan.md` §1 は一律に `read_bytes().decode("utf-8")` としており、`AGENTS.md` の BOM 保持・拒否境界が曖昧である<br>・`_lib/fs.py` の `write_text_atomic()`（L75-89）は `normalized` へ LF 化し、既存比較も `not existing_raw.startswith(b"\xef\xbb\xbf")` を前提としているため、`preserve_eol=True` 時の改行非変換・既存比較仕様が未定義である | ファイル別の BOM 契約（`AGENTS.md` は先頭マーカーを隠す BOM のみ拒否して既存 BOM バイトを保持、`.gitattributes`・`CLAUDE.md` は一律拒否）と、`fs.py` の `read_text_utf8`（`preserve_eol` 時 `newline=""` 相当の生改行読込）・`write_text_atomic`（`preserve_eol=True` 時は正規化せず `content` 生 UTF-8 バイト比較・書込）を明記する |
| **`CLAUDE.md` symlink／dir 事前検証の抜け穴** | ・現行 `install.py:665` と `upgrade.py:1391` は `claude_dst.is_file()` のみ判定しており、破損 symlink・ディレクトリを素通りする<br>・特に `upgrade.py` では Step 2 の全ファイル更新後に Step 4 の `sync_agents.py` で初めて失敗し、途中更新状態が残るおそれがある<br>・また `upgrade.py` の既存 `_strip_override_block_for_upgrade()`（L858-955）は `AICO:OVERRIDE:END` 以降テキスト禁止ルールが混在するため、`CLAUDE.md` 検証へそのまま流用できない | `install.py`・`upgrade.py` とも `is_symlink() or (exists() and not is_file())` を `is_file()` より先に検査し、`upgrade.py` には汎用マーカー検証ヘルパーを standalone で切り出す方針を `plan.md` に明記する |
| **旧版移行・非リスト `tools`・案内文** | ・`install.py` が旧版 `@AGENTS.md` 1 行のみの既存 `CLAUDE.md` も無変更で通過させて後続 `init` で移行する不変条件、`upgrade.py` で `cur_manifest["tools"]` が非リスト不正値だった場合の事前検証、および旧エラー案内文（「`AGENTS.md` のマーカー外へ移し削除」）を新仕様（マーカー修復・UTF-8 変換・symlink 解消等）へどう刷新するかが未記載である | `install.py` の `CLAUDE.md` 無変更不変条件、`upgrade.py` の `cur_tools` 判定ルール（不正型時の停止有無）、および `install.py` / `upgrade.py` のエラー案内文言方針を明記する |

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-31）
- **理由**：`AGENTS.md` の BOM 保持契約・`fs.py` の `preserve_eol` 仕様・`install.py` / `upgrade.py` の事前検証および案内文方針を整合させるため。

## 修正内容

- **反映先**：[plan.md](../../plan.md) §1・§3・ステップ 3・4 および [001-impact-analysis.md](../../notes/001-impact-analysis.md) §2・§3・§5（作業ブランチ未コミット、再確認後にコミット予定）。
- **BOM 契約と `_lib/fs.py`**：`AGENTS.md` は `reject_bom=False`（先頭マーカーを隠す BOM のみ拒否し本文前 BOM バイトを保持）、`.gitattributes`・`CLAUDE.md` は一律 `reject_bom=True` とし、`_lib/fs.py` の `read_text_utf8` / `write_text_atomic` における `preserve_eol=True` 生バイト比較・書込仕様を明記した。
- **symlink／非ファイル先行検査**：`install.py`・`upgrade.py` とも `AGENTS.md`・`CLAUDE.md`・`.gitattributes` に対して `is_symlink() or (exists() and not is_file())` を `is_file()` より先に検査する仕様を明記した。
- **`install.py` / `upgrade.py` 境界と案内文刷新**：`install.py` の既存独自 `CLAUDE.md`（旧版 1 行含む）無変更通過不変条件、`upgrade.py` の汎用マーカー検証ヘルパー `_validate_html_markers()` 切り出しおよび `cur_manifest["tools"]` 非リスト／非文字列要素の事前停止判定、ならびに旧エラー案内文を原因別の新仕様文言へ刷新する方針を明記した。

## 独立再確認結果

- **判定**：解消（`done`・2026-12-31）
- **照合結果**：
  - [plan.md](../../plan.md) §1 に `_lib/fs.py` の `read_text_utf8(..., reject_bom=False, preserve_eol=False)`・`write_text_atomic(..., preserve_eol=False)` の生改行読込・生バイト一致比較・原子的書込契約が明記され、ファイル別 BOM 契約（`AGENTS.md` のみ `reject_bom=False` で先頭 `<!-- AICO:BEGIN -->` を隠す BOM のみ拒否＋本文前 BOM 保持、`.gitattributes`・`CLAUDE.md` は一律 `reject_bom=True`［`claude` 無効時は保護＋`WARN`］）が実物（`install.py:645-660`・`upgrade.py:612-621, 1385`・`doctor.py:943-947`・`tests/test_lifecycle.py:224-237, 3791-3797`）と整合している。
  - `install.py`・`upgrade.py` の双方で `AGENTS.md`・`CLAUDE.md`・`.gitattributes` に対して `is_symlink() or (exists() and not is_file())` を `is_file()` より先に検査する仕様が明記されている。
  - `install.py` の既存独自 `CLAUDE.md`（旧版 `@AGENTS.md` 1 行含む）無変更通過不変条件、`upgrade.py` の `_strip_override_block_for_upgrade()` からの `_validate_html_markers()` 切り出し（厳密行分割使用）と `cur_manifest["tools"]` の非リスト／非文字列要素による Step 2 書き込み前 `UpgradeError` 停止、および原因別の新案内文刷新方針が明記されている。
- **実行環境**：Linux `7.0.0-56-generic` (`x86_64`) / Python `3.14.4` / uv `0.13.8` (`x86_64-unknown-linux-gnu`) / 比較基点 `main` (`6151667`)
- **未確認事項**：未実装段階のため `install.py`・`upgrade.py` の動作検証および Windows 11 環境検証は未実施である。
