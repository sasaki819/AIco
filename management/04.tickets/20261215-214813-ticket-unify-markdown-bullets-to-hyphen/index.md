---
id: 20261215-214813-ticket-unify-markdown-bullets-to-hyphen
title: Markdown 箇条書き記号をハイフン（- ）へ全面統一する
status: open
created: 2026-12-15 21:48:13
updated: 2026-12-15 21:48:13
phase: drafting
phase_status: working
branch: feature/20261215-214813-ticket-unify-markdown-bullets-to-hyphen
parent: null
children: []
discussions: []
adrs: []
---

# Markdown 箇条書き記号をハイフン（- ）へ全面統一する

## 概要

配布原本（`template/`・`installer/`）・公開および仕様ドキュメント（`docs/`）・自動テスト（`tests/`）・ルート文書（`README.md`・`AGENTS.md` マーカー外）における Markdown 箇条書き記号を `* ` から `- ` へ全面統一する。  
ルート直下の運営領域（`.agents/`・`management/01.manual/`・`management/templates/`・`management/scripts/` 等）は配布原本分離規約に従い手作業で改造せずリリース前自己適用（`tools/aico.sh update --source .`）へ委ね、既存の過去管理記録（`management/02.discussions/`・`03.adr/`・`04.tickets/`・`05.runbooks/`）は対象外とする。

## AC（受け入れ条件）

* [ ] `template/`（`AGENTS.md`・`.agents/skills/`・`management/01.manual/`・`management/templates/`）・`docs/`（`01.tips/`〜`04.user-guide/`）・`installer/migrations/README.md`・ルート文書（`README.md`・`AGENTS.md` マーカー外）の Markdown 箇条書き記号が `- ` へ統一されていること（コードブロックや強調・斜体・水平線等の非箇条書き記法を破損しないこと）
* [ ] `aico-write-markdown`（`template/management/templates/optional-skills/aico-write-markdown/`）および `docs/01.tips/write-markdown.md` 等の文書作成規約・例示で箇条書き記号が `- ` に統一されていること
* [ ] `docs/04.user-guide/` と `template/management/01.manual/` の完全一致が維持され、関連テスト（`tests/`）の更新後に `python3 -m unittest discover -s tests -v`（Linux・Windows 11 検証 VM）および `doctor.py --strict` が全件通過すること

## DoR（着手合意）

* **任せる範囲**：対象ファイルの `* ` → `- ` 一括変換（誤変換防止検証含む）、文書作成スキル規約の整備、テスト更新、Linux および Windows 11 検証 VM での自動テスト検証
* **未決事項**：`CHANGELOG.md`（過去リリース履歴）をルート文書に含めるか履歴保持のため対象外とするか、および `aico-write-markdown` で `- ` を標準記号として明記するかは着手時または `plan` で確定する
* **着手合意**：未合意

## 現在地

* **状況**：起票完了（`open / drafting / working`）
* **ブロッカー（確認待ち）**：なし（DoR 合意待ち）
* **次に取る行動**：DoR を確認・合意し、`aico-ticket-start` で作業ブランチを作成する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

変更されたプロジェクト資産はない。

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：
* **未検証項目と人の判断結果**：なし
* **プロジェクト側設計書・仕様書の更新確認**：未確認（不要時は理由を記載する）
* **ADR の要否判断**：未確認（不要時は理由、作成時は相対リンクを記載する）
* **関連記録への導線確認**：未確認

## 親子チケット・関連

<!-- 親・子チケット、議事録、ADR への相対リンクを記載する -->
