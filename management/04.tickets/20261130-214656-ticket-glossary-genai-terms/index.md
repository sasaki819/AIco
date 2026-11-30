---
id: 20261130-214656-ticket-glossary-genai-terms
title: docs/02.policy/02.glossary-and-overview.md への生成AI関連用語定義の追加
status: open
created: 2026-11-30 21:46:56
updated: 2026-11-30 21:46:56
phase: drafting
phase_status: working
branch: feature/20261130-214656-ticket-glossary-genai-terms
parent: null
children: []
discussions: []
adrs: []
---

# docs/02.policy/02.glossary-and-overview.md への生成AI関連用語定義の追加

## 概要

AIco の文書・運用において、「コンテキストファイル」「ハーネス（実行ハーネス）」「スキル」「サブエージェント」「ワーカー」などの生成 AI 関連用語は、ツール・ベンダーや個人によって呼称や意味の範囲が異なりやすい。  
本チケットでは、AIco を利用・検討・設計する人と AI が共通の語彙で認識を揃えられるよう、[docs/02.policy/02.glossary-and-overview.md](../../../docs/02.policy/02.glossary-and-overview.md) に生成 AI 関連用語の定義および類似語の使い分けを追加・整備する。

## AC（受け入れ条件）

* [ ] [docs/02.policy/02.glossary-and-overview.md](../../../docs/02.policy/02.glossary-and-overview.md) に、「コンテキストファイル」「ハーネス（実行ハーネス）」を含む生成 AI 関連の主要用語（対象語彙は計画フェーズで合意した一覧）について、AIco における意味と役割が明確に定義されていること。
* [ ] 人やツールによって呼称・解釈が揺れやすい類似語について、AIco における採用語・混同しやすい語・使い分けが整理されていること。
* [ ] 追加・更新した用語定義が、既存のポリシー文書（`docs/02.policy/`）・仕様書（`docs/03.spec/`）・ユーザーガイド（`docs/04.user-guide/`）における実際の用語使用と矛盾していないこと（表記揺れや矛盾が見つかった場合は、計画フェーズで合意した範囲で整合させること）。
* [ ] [docs/02.policy/02.glossary-and-overview.md](../../../docs/02.policy/02.glossary-and-overview.md) の記載がポリシー層の粒度制約（具体的なキー名・モデル名・ツール固有パスの詳細を持ち込まない）および Markdown 品質規約を満たし、`python3 -m unittest discover -s tests -v` および `tools/aico.sh doctor --strict` が正常終了すること。

## DoR（着手合意）

* **任せる範囲**：AIco 内の既存文書（`docs/02.policy/`・`docs/03.spec/`・`docs/04.user-guide/` 等）を横断調査して生成 AI 関連の候補用語一覧を抽出し、[docs/02.policy/02.glossary-and-overview.md](../../../docs/02.policy/02.glossary-and-overview.md) への追記案を作成する作業は AI に任せる。対象語彙の採否・定義内容および他文書への波及修正範囲は人間と合意する。
* **未決事項**：
  * 追加対象とする生成 AI 関連用語の範囲（「コンテキストファイル」「ハーネス」以外に、スキル・サブエージェント・ワーカー・AI ツール・コンテキスト・プロンプト／事前プロンプト・条件付きの指示ルール・独立コンテキスト・ユーザーレベル設定などのうちどこまで含めるか）。
  * [docs/02.policy/02.glossary-and-overview.md](../../../docs/02.policy/02.glossary-and-overview.md) 内での章立て構成（既存の「3. 基本用語」「4. 用語の統制」へ統合するか、生成 AI 関連用語の専用セクションを設けるか）。
  * 既存ポリシー・仕様書・ユーザーガイド側で用語の表記揺れが見つかった場合に、本チケット内で一括修正するか、別チケットに分離するか。
* **着手合意**：未合意

## 現在地

* **状況**：起票完了
* **ブロッカー（確認待ち）**：なし
* **次に取る行動**：DoR を確認し `aico-ticket-start` で作業ブランチを作成する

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

* 対象ポリシー：[docs/02.policy/02.glossary-and-overview.md](../../../docs/02.policy/02.glossary-and-overview.md)
* 関連ポリシー：[docs/02.policy/06.agent-and-skills.md](../../../docs/02.policy/06.agent-and-skills.md)
