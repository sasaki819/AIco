---
id: 20261229-161847-ticket-mirror-all-custom-skill-files
title: 導入先の独自スキルにある画像などのファイルを、同期先へ同じ内容で写す
status: cancelled
created: 2026-12-29 16:18:47
updated: 2026-12-30 19:58:11
phase: drafting
phase_status: working
branch: feature/20261229-161847-ticket-mirror-all-custom-skill-files
parent: null
children: []
discussions: []
adrs: []
---

# 導入先の独自スキルにある画像などのファイルを、同期先へ同じ内容で写す

## 概要

`sync_agents.py` は、`.agents/skills/` のスキルを、Claude Code 用の `.claude/skills/` と、GitHub Copilot 用の `.github/skills/` へ写す。  
導入先が作った独自スキルに、画像などのテキストではないファイルがあると、警告なしで写さない。`doctor.py` も正常と表示するため、気づきにくい。  
スキルのフォルダにあるファイルを、すべて同じ内容で写すようにする。

[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md) の設計中に見つけた。  
ほかの不具合とは別の、同期の仕組みを変える必要があるため、別のチケットに分けた。

### 今の動作

2026-12-29 に、`0172bbc` の配布原本を導入した模擬リポジトリで確かめた。  
結果は、`.claude/skills/` と `.github/skills/` で同じだった。どの場合も、`sync_agents.py`・`sync_agents.py --check`・`doctor.py` は、エラーも警告も出さない。

| 独自スキルのファイル | 同期先での結果 |
| :--- | :--- |
| 画像（PNG）・Shift_JIS のテキスト | 写らない。手で置いても、次の同期で削除される（画像と `.claude/skills/` で確認） |
| シンボリックリンク | 写らない |
| BOM と CRLF を含む CSV | BOM が消え、改行が LF に変わる（Excel で開くと文字化けするおそれがある） |
| CRLF のテキスト | 改行が LF に変わる |
| UTF-8（BOM なし）・LF のテキスト | 同じ内容で写る |

- 原因は、`_lib/agents_sync.py` がすべてのファイルを UTF-8 のテキストとして読み、読めないファイルを飛ばすことである。
- AIco が提供するスキル（`aico-*`）は、UTF-8（BOM なし）・LF のテキストだけなので、影響はない。

## AC（受け入れ条件）

- [ ] 1：独自スキルのフォルダにある UTF-8 ではないファイル（画像・Shift_JIS のテキストなど）が、`.claude/skills/` と `.github/skills/` へ同じ内容で写ること。
- [ ] 2：写らないファイルや、内容を変えて写すファイルがある場合は、`sync_agents.py` と `doctor.py` が知らせること。
- [ ] 3：同期先にファイルがない場合や、内容が違う場合に、`sync_agents.py --check` と `doctor.py` が検出すること。
- [ ] 4：`aico-*` のスキルの同期と、`management/custom/skills/` による追記の動作が変わらないこと。続けて 2 回実行しても、2 回目に差分が出ないこと。
- [ ] 確定した動作に合わせて、仕様書（`docs/03.spec/05.agent-config.md`・`07.scripts.md`）の関連箇所を更新すること。
- [ ] 自動テストを追加し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・仕様書（`docs/03.spec/`）・ユーザーガイド（`docs/04.user-guide/`）・自動テスト（`tests/`）の調査・設計・実装・検証。同じファイル（`_lib/agents_sync.py`・`doctor.py`）を変更するため、[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md) を統合した後に着手する。
- **未決事項**：次の点は `aico-ticket-plan` で確定する。
  - BOM や CRLF を含むテキストを、同じ内容で写すか、今のように UTF-8（BOM なし）・LF に揃えるか
  - シンボリックリンクを、リンク先の内容で写すか、写さずに知らせるか
- **着手合意**：未合意

## 現在地

- **状況**：中止（`drafting` / `working` 時点で方針転換により中止）
- **中止理由**：[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md) で導入先独自スキル（非 `aico-*`）の同期・削除・検査を AIco 管轄外へ戻す方針を決定したため、本チケットの前提が消滅した。
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：なし（新方針にもとづく後続チケットで対応する）

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

変更されたプロジェクト資産はない。

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：
- **未検証項目と人の判断結果**：なし
- **プロジェクト側設計書・仕様書の更新確認**：未確認（不要時は理由を記載する）
- **ADR の要否判断**：未確認（不要時は理由、作成時は相対リンクを記載する）
- **関連記録への導線確認**：未確認

## 親子チケット・関連

- 関連チケット（発見元。先に統合する）：[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md)
- 中止根拠 ADR：[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md)
- 関連議事録：[20261230-181842-discussion-aico-non-interference-boundary-cleanup](../../02.discussions/20261230-181842-discussion-aico-non-interference-boundary-cleanup.md)
