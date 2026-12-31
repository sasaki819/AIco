---
id: planning-round1-004-adr-ac6-exception-and-doc-test-gaps
title: claude 無効時異常の ADR・AC 6 解釈差および文書・テスト対象漏れ
status: done
created: 2026-12-31 19:43:37
updated: 2026-12-31 19:54:22
severity: major
reviewer: worker-high
---

# claude 無効時異常の ADR・AC 6 解釈差および文書・テスト対象漏れ

## 対象

- 比較基点：`main`（`6151667`）
- [plan.md](../../plan.md) §2・§3・検証方針・判断ログ（L22-62）
- [001-impact-analysis.md](../../notes/001-impact-analysis.md) §3・§4・§5（L35-61）
- 関連 ADR：[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md) §5
- チケット本体：[index.md](../../index.md) AC 6（L32）
- 照合対象：`docs/03.spec/05.agent-config.md:83`・`docs/03.spec/07.scripts.md:361, 522`・`docs/03.spec/08.adoption-and-migration.md:124, 256-257, 284-286`・`tests/test_lifecycle.py:2533-2548, 3791-3797`・`tests/test_user_guide.py:1046`

## 指摘内容と根拠

`claude` 無効化時異常の扱いについて ADR／AC 6 の文言と `plan.md` に解釈差があり、また影響する仕様書・テスト項目のリストに抜け漏れがある。

| 論点 | 現状と根拠 | 推奨修正 |
| :--- | :--- | :--- |
| **ADR §5・AC 6 との解釈差** | ・ADR §5 表「異常時（fail-closed）」とチケット AC 6 は、非 UTF-8・マーカー破損・シンボリックリンク／ディレクトリを一律 `ERROR` 停止と読める記述である<br>・`plan.md` §2 は `claude` 無効時にマーカー破損のみ `ERROR`、非 UTF-8・BOM・symlink／dir は保護＋`WARN` としており、現行実装（`_lib/agents_sync.py:1098-1102`, `upgrade.py:1391`, `tests/test_daily_scripts.py:6105-6117`）の非干渉仕様とは整合するが、ADR／AC 6 との差分合意が `plan.md` 判断ログやチケットに明記されていない | `claude` 無効時の例外（「マーカー破損のみ `ERROR`、非 UTF-8・BOM・symlink／dir は保護＋`WARN`」）を人間合意の上で AC 6 の解釈または ADR §5 補足として明文化し、実装後の照合齟齬を防ぐ |
| **仕様書の更新対象漏れ** | ・`docs/03.spec/05.agent-config.md:83`（ツール無効化時の `CLAUDE.md` 削除記述）が変更対象から漏れている<br>・`docs/03.spec/07.scripts.md:361`（`sync_agents.py` の JSON `data` 契約）および `L522`（読込不可ファイル表 `\| CLAUDE.md \| 3・4 \|`）が漏れている<br>・`docs/03.spec/08.adoption-and-migration.md:124` および `L256` には `.gitattributes` を LF 正規化する旧仕様が明記されており、改行保持化に合わせた更新が必要である | `notes/001-impact-analysis.md` §4 と `plan.md` ステップ 2 へ上記 3 箇所の更新対象を追記する（`04.user-guide.md` の FAQ `Q3` 番号維持も `plan.md` へ明記すると確実である） |
| **テスト影響・新規テストの網羅不足** | ・`tests/test_lifecycle.py:2533-2548` は既存 CRLF `.gitattributes` の LF 化をアサートしており期待値反転が必要だが、具体的な更新内容が未記載である<br>・`tests/test_lifecycle.py:3791-3797`（`AGENTS.md` マーカー前 BOM 保持回帰）、`tests/test_user_guide.py:1046`（箇条書き `- ` 統一制約）、`notes/001-impact-analysis.md:33` で約束した `_lib/markers.py` と `installer/` ヘルパーの一致検証テストが一覧に具体化されていない<br>・`install.py` の独自 `CLAUDE.md` 通過・既導入マーカー停止・symlink／dir 停止、`upgrade.py` の `claude` 有効時 symlink／dir 事前停止および無効時 マーカー破損のみ停止、`AGENTS.md` / `.gitattributes` の改行保持境界テスト（最終行改行なし・混在・単独 `\r`）の網羅記載も不足している | `plan.md` 検証方針および `notes/001-impact-analysis.md` §5 へ上記回帰・一致検証・境界テストケースを具体列挙する |

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-31）
- **理由**：`claude` 無効時異常の例外解釈を判断ログおよび記録へ明記し、仕様書・テスト対象漏れを補完するため。

## 修正内容

- **反映先**：[index.md](../../index.md) AC 6・[plan.md](../../plan.md) ステップ 2・検証方針・判断ログおよび [001-impact-analysis.md](../../notes/001-impact-analysis.md) §4・§5（作業ブランチ未コミット、再確認後にコミット予定）。
- **AC 6・ADR §5 例外解釈**：ADR 本体は統合ブランチ責務のため変更せず、`claude` 無効化時のみマーカー破損を `ERROR` 停止とし非 UTF-8・BOM・symlink／ディレクトリを非干渉優先で保護＋`WARN` とする人間合意済み解釈を `index.md` AC 6 および `plan.md` 判断ログへ明記した。
- **仕様書・ガイド対象補完**：`docs/03.spec/05.agent-config.md:83`・`docs/03.spec/07.scripts.md:361,522`・`docs/03.spec/08.adoption-and-migration.md:124,256` および `docs/04.user-guide/04.user-guide.md` FAQ `Q3` 番号維持を `notes/001-impact-analysis.md` §4 と `plan.md` ステップ 2 へ追記した。
- **テスト詳細列挙**：`tests/test_lifecycle.py:2533-2548`（期待値反転）・`L3791-3797`（`AGENTS.md` マーカー前 BOM 保持回帰）、`tests/test_user_guide.py:1046`、`_lib/markers.py` と `installer/` ヘルパー一致検証、`install.py` / `upgrade.py` 事前検証・改行保持境界・Cat 3/4/5 重複なしテストを `plan.md` 検証方針と `notes/001-impact-analysis.md` §5 へ具体列挙した。

## 独立再確認結果

- **判定**：解消（`done`・2026-12-31）
- **照合結果**：
  - `claude` 無効時異常の例外解釈（マーカー破損のみ `ERROR` 停止、非 UTF-8・BOM・シンボリックリンク／ディレクトリは保護＋`WARN`）が [index.md](../../index.md) AC 6 および [plan.md](../../plan.md) 判断ログへ明記され、ADR 本体は統合ブランチ責務のため不変更であることも実物差分（`git status`）で確認した。
  - [001-impact-analysis.md](../../notes/001-impact-analysis.md) §4 および [plan.md](../../plan.md) ステップ 2 に、`docs/03.spec/05.agent-config.md:83`・`docs/03.spec/07.scripts.md:361, 522`・`docs/03.spec/08.adoption-and-migration.md:124, 256` および `docs/04.user-guide/04.user-guide.md` FAQ `Q3`・`Q8` 番号維持が追記され、`template/CLAUDE.md` の参照 0 件も `rg` で確認した。
  - `plan.md` 検証方針および `notes/001-impact-analysis.md` §5 に、`tests/test_lifecycle.py:2533-2548`（期待値反転）・`L3791-3797`（`AGENTS.md` マーカー前 BOM 保持回帰）、`tests/test_user_guide.py:1046`（箇条書き `- ` 統一）、`_lib/markers.py` と `installer/` ヘルパー一致検証、`install.py` / `upgrade.py` 事前検証・改行保持境界・Cat 3/4/5 重複なしテストが具体列挙されている。
- **実行環境**：Linux `7.0.0-56-generic` (`x86_64`) / Python `3.14.4` / uv `0.13.8` (`x86_64-unknown-linux-gnu`) / 比較基点 `main` (`6151667`)
- **未確認事項**：未実装段階のため仕様書・マニュアルの改訂結果および `tests/` 全件実行は未実施である。
