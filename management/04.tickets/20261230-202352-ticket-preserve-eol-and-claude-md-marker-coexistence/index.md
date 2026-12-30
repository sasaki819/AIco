---
id: 20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence
title: 共存ファイルのマーカー外改行コードを保持し、CLAUDE.md をマーカー共存管理へ移行する
status: open
created: 2026-12-30 20:23:52
updated: 2026-12-30 20:23:52
phase: drafting
phase_status: working
branch: feature/20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence
parent: null
children: []
discussions: [20261230-181842-discussion-aico-non-interference-boundary-cleanup]
adrs: [20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence]
---

# 共存ファイルのマーカー外改行コードを保持し、CLAUDE.md をマーカー共存管理へ移行する

## 概要

[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md) にもとづき、共存ファイル（`AGENTS.md`・`.gitattributes`・`CLAUDE.md`）のマーカー外改行コードを保持するよう修正し、`CLAUDE.md` を `sync_agents.py` によるマーカー共存管理へ移行する。  
既存の独自 `CLAUDE.md` を持つプロジェクトへ退避エラーなしで AIco を導入・更新でき、かつ `claude` 無効化時にも導入先本文を壊さず撤去できる状態を実現する。

## AC（受け入れ条件）

- [ ] 1：`installer/install.py`・`installer/upgrade.py` が `AGENTS.md` およびルート `.gitattributes` へ追記・置換する際、マーカー外の改行コード（CRLF 等）を変更せず保持すること。
- [ ] 2：Claude Code 実機において `<!-- AICO:BEGIN -->` / `@AGENTS.md` / `<!-- AICO:END -->` 形式で `@AGENTS.md` が展開されて読み込まれることを確認すること（展開されない場合は ADR 見直し条件に従い方針を再協議する）。
- [ ] 3：`sync_agents.py`（`_lib/agents_sync.py`）が `claude` 有効時に `CLAUDE.md` をマーカー共存管理し、未存在時の新規作成・旧版 `@AGENTS.md` 1 行からの自動移行・既存独自 `CLAUDE.md` へのマーカー追記（改行コード保持）を行うこと。
- [ ] 4：既存独自 `CLAUDE.md` のコードフェンス外に手書きの `@AGENTS.md` 行が既にある場合は、二重記載を避けて自動追記をスキップし案内すること。
- [ ] 5：`claude` 無効化時、マーカー外が空であれば `CLAUDE.md` を削除し、マーカー外に本文があればマーカーブロックと連結空行のみ除去して本文と改行コードを保持し、マーカーを持たない独自 `CLAUDE.md` は保護すること。
- [ ] 6：`CLAUDE.md` が非 UTF-8・マーカー破損・シンボリックリンク／ディレクトリの場合は fail-closed（`ERROR`）で停止し、`doctor.py`（Category 3・4・5）と `install.py`・`upgrade.py` の事前検証が新仕様と整合すること。
- [ ] 7：未使用の `template/CLAUDE.md` の扱いを整理し、確定した仕様に合わせてポリシー（`docs/02.policy/06.agent-and-skills.md`）、仕様書（`docs/03.spec/01.directory-and-naming.md`・`05.agent-config.md`・`07.scripts.md`・`08.adoption-and-migration.md`）、ユーザーガイド・マニュアルを更新すること。
- [ ] 8：自動テストを更新・追加し、Linux および Windows 11（管理者／通常権限）で `python3 -m unittest discover -s tests -v` 全件通過と `tools/aico doctor --strict` 通過を確認すること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー（`installer/`）・ポリシー／仕様書／ガイド（`docs/`）・自動テスト（`tests/`）の調査・設計・実装・検証とする（同じファイルを変更するため、原則として [20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope](../20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/index.md) 統合後に着手する）。
- **未決事項**：次の点は `aico-ticket-plan` で確定する。
  - Claude Code 実機での `<!-- AICO:BEGIN -->` 直下 `@AGENTS.md` 展開検証結果
  - 既存独自 `CLAUDE.md` への追記位置（先頭か末尾か）および手書き `@AGENTS.md` 共存時の `doctor.py` / `sync_agents.py` の通知区分（`OK` / `WARN`）
  - 共存ファイル（`AGENTS.md`・`.gitattributes`・`CLAUDE.md`）のマーカー外改行コード保持ロジックを共通化する範囲（`installer/` の standalone 制約を考慮）
  - 未使用の `template/CLAUDE.md` を削除するかマーカー付き原本として活用するか
- **着手合意**：未合意

## 現在地

- **状況**：起票完了
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：DoR を確認し `aico-ticket-start` で作業ブランチを作成する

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

- 議事録：[20261230-181842-discussion-aico-non-interference-boundary-cleanup](../../02.discussions/20261230-181842-discussion-aico-non-interference-boundary-cleanup.md)
- 関連 ADR：[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md)
- 先行推奨チケット：[20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope](../20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/index.md)
