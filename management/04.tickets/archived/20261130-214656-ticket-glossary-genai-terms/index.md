---
id: 20261130-214656-ticket-glossary-genai-terms
title: docs/02.policy/02.glossary-and-overview.md への生成AI関連用語定義の追加と v0.2.1 リリース
status: done
created: 2026-11-30 21:46:56
updated: 2026-12-02 14:52:00
phase: closing
phase_status: done
branch: feature/20261130-214656-ticket-glossary-genai-terms
parent: null
children: []
discussions: []
adrs: []
---

# docs/02.policy/02.glossary-and-overview.md への生成AI関連用語定義の追加と v0.2.1 リリース

## 概要

AIco の文書・運用において、「コンテキストファイル」「ハーネス（実行ハーネス）」「スキル」「サブエージェント」「ワーカー」などの生成 AI 関連用語は、ツール・ベンダーや個人によって呼称や意味の範囲が異なりやすい。  
本チケットでは、AIco を利用・検討・設計する人と AI が共通の語彙で認識を揃えられるよう [docs/02.policy/02.glossary-and-overview.md](../../../../docs/02.policy/02.glossary-and-overview.md) に生成 AI 関連用語の定義および類似語の使い分けを追加・整備し、あわせて `v0.2.0` 以降の変更（本件および `v0.2.0` 後に統合された文書・運用更新を含む）を **`v0.2.1`**（パッチバージョンアップ）としてリリースする。

## AC（受け入れ条件）

* [x] **生成 AI 関連用語の定義**：[docs/02.policy/02.glossary-and-overview.md](../../../../docs/02.policy/02.glossary-and-overview.md) に、「コンテキストファイル」「ハーネス（実行ハーネス）」を含む生成 AI 関連の主要用語（対象語彙は計画フェーズで合意した一覧）について、AIco における意味と役割が明確に定義されていること。
* [x] **類似語の統制と使い分け**：人やツールによって呼称・解釈が揺れやすい類似語について、AIco における採用語・混同しやすい語・使い分けが整理されていること。
* [x] **既存文書との整合**：追加・更新した用語定義が、既存のポリシー文書（`docs/02.policy/`）・仕様書（`docs/03.spec/`）・ユーザーガイド（`docs/04.user-guide/`）における実際の用語使用と矛盾していないこと（表記揺れや矛盾が見つかった場合は、計画フェーズで合意した範囲で整合させること）。また、ポリシー層の粒度制約（具体的なキー名・モデル名・ツール固有パスの詳細を持ち込まない）および Markdown 品質規約を満たすこと。
* [x] **バージョン・CHANGELOG 整備**：`template/management/aico-manifest.json`（`aico_version`）・`installer/install.py`・`installer/upgrade.py`（`AICO_VERSION`）が `0.2.1` へ統一され、[CHANGELOG.md](../../../../CHANGELOG.md) に [docs/03.spec/08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md) 4.2 節の必須項目を満たす `v0.2.1` エントリ（`v0.2.0` 以降の全変更内容・変更意図・移行要否と手順・検証済み／未確認環境）が記録されていること。
* [x] **ドッグフーディング自己適用と検証通過**：統合ブランチ（`main`）上で `tools/aico.sh update --source .` による自己適用が完了して `management/aico-manifest.json` の `aico_version` が `0.2.1` へ更新され、`tools/aico.sh doctor --strict`（`ERROR=0 / WARN=0`）および計画フェーズで合意した検証環境での自動テスト（`unittest discover -s tests -v`）が全件通過すること。
* [x] **`v0.2.1` タグ発行と `latest` ブランチ更新・公開確認**：自己適用コミットを含む最終コミットに注釈付きタグ `v0.2.1` を発行し、同一コミットを指す `latest` ブランチ（fast-forward 専用・同名タグなし）を更新して開発元リポジトリ（`origin`）へ push し、公開ミラー（GitHub）への反映が確認されていること。

## DoR（着手合意）

* **任せる範囲**：AIco 内の既存文書（`docs/02.policy/`・`docs/03.spec/`・`docs/04.user-guide/` 等）の横断調査、生成 AI 関連の候補用語一覧・定義案のドラフト作成、`v0.2.0..HEAD` の変更棚卸し、バージョン定数・`CHANGELOG.md` の更新、自動テスト実行、および人間承認後の自己適用・`v0.2.1` タグ発行・`latest` 更新・push は AI に任せる。対象語彙の採否・定義内容・他文書への波及修正範囲および最終リリース実行は人間と合意する。
* **未決事項（計画フェーズで調査・合意）**：
  * 追加対象とする生成 AI 関連用語の範囲（「コンテキストファイル」「ハーネス」以外に、スキル・サブエージェント・ワーカー・AI ツール・コンテキスト・プロンプト／事前プロンプト・条件付きの指示ルール・独立コンテキスト・ユーザーレベル設定などのうちどこまで含めるか）。
  * [docs/02.policy/02.glossary-and-overview.md](../../../../docs/02.policy/02.glossary-and-overview.md) 内での章立て構成（既存の「3. 基本用語」「4. 用語の統制」へ統合するか、生成 AI 関連用語の専用セクションを設けるか）。
  * 既存ポリシー・仕様書・ユーザーガイド側で用語の表記揺れが見つかった場合に、本チケット内で一括修正するか、別チケットに分離するか。
  * `v0.2.1` リリース時の自動テスト検証対象環境（Linux 実機のみとするか、前回 `v0.2.0` と同様に Windows 11 実機も実施するか）。
* **着手合意**：合意済み（2026-11-30）

## 現在地

* **状況**：完了（`done / closing / done`、2026-12-02 人間承認によりクローズ）
* **ブロッカー（確認待ち）**：なし
* **次に取る行動**：なし（`v0.2.1` リリースおよび一覧再生成完了）

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `CHANGELOG.md` |
| `M` | `docs/02.policy/02.glossary-and-overview.md` |
| `M` | `docs/03.spec/05.agent-config.md` |
| `M` | `installer/install.py` |
| `M` | `installer/migrations/README.md` |
| `M` | `installer/upgrade.py` |
| `M` | `template/management/aico-manifest.json` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：
  * AC1（生成 AI 関連用語の定義）：[docs/02.policy/02.glossary-and-overview.md](../../../../docs/02.policy/02.glossary-and-overview.md) 4 章に計画合意済みの 11 語を定義し、独立レビュー／独立再確認を通過した。
  * AC2（類似語の統制と使い分け）：同 5.2 節に 9 語の採用語・混同しやすい語・使い分けを整理し、5 章リード文の整合修正（指摘 003）も独立再確認を通過した。
  * AC3（既存文書との整合）：[docs/03.spec/05.agent-config.md](../../../../docs/03.spec/05.agent-config.md) L29 の表記揺れを統一し、既存ポリシー・仕様書・ユーザーガイドとの無矛盾・ポリシー粒度制約・Markdown 品質規約を独立レビューおよび `doctor --strict` で確認した。
  * AC4（バージョン・CHANGELOG 整備）：配布原本 3 箇所（`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py`）を `0.2.1` へ統一し、`installer/migrations/README.md` および [CHANGELOG.md](../../../../CHANGELOG.md)（`## [v0.2.1] - 2026-12-02`）を `docs/03.spec/08.adoption-and-migration.md` 4.2 節に準拠して整備した。
  * AC5（ドッグフーディング自己適用と検証通過）：`main` マージ（`6f9e265`）後に `tools/aico.sh update --source .` を実行して `management/aico-manifest.json`（`aico_version: 0.2.1`）および `management/01.manual/05.worker-models.md` を更新（コミット `fd195fb`）。`tools/aico.sh doctor --strict` `OK=9 / WARN=0 / ERROR=0`、Linux（Python 3.14.4 / `uv` 0.13.8）自動テスト 38/38 OK、Windows 11 VM（PowerShell / `core.autocrlf=true`・フレッシュクローン検証、Python 3.15.2 / `uv` 0.13.10）管理者権限 38/38 OK・`gsudo -i Medium` 一般権限 36 ok / 2 skipped（`WinError 1314`）を確認し、`CHANGELOG.md` 記載との完全一致を照合した。
  * AC6（`v0.2.1` タグ発行と `latest` ブランチ更新・公開確認）：コミット `fd195fb9c6b7aae9870ae9ca8c2b2dbb8e6a04c0` に対して注釈付きタグ `v0.2.1`（`b60cefd48be517298cb04283247828a57a8ba98e`）および fast-forward 専用 `latest` ブランチ（同名タグなし）を発行・push し、`git ls-remote` で開発元（GitLab `origin`）と公開ミラー（GitHub）の双方で同一コミットへの反映を確認した。
* **未検証項目と人の判断結果**：なし（macOS 実機・全 4 AI ツール横断実機確認は `CHANGELOG.md` の未確認環境欄へ明記済み）
* **プロジェクト側設計書・仕様書の更新確認**：[docs/02.policy/02.glossary-and-overview.md](../../../../docs/02.policy/02.glossary-and-overview.md) および [docs/03.spec/05.agent-config.md](../../../../docs/03.spec/05.agent-config.md) を更新済み（他仕様書の追加変更不要を確認）
* **ADR の要否判断**：不要（既存の 3 層構造・用語統制および `docs/03.spec/08.adoption-and-migration.md` のリリース手順の範囲内であり、新たなアーキテクチャ方針変更を伴わないため）
* **関連記録への導線確認**：対象ポリシー・リリース仕様・`CHANGELOG.md`・前回リリースチケット・レビュー記録（[review/index.md](review/index.md)）への相対リンクおよび整合を `doctor --strict` で確認済み

## 親子チケット・関連

* 対象ポリシー：[docs/02.policy/02.glossary-and-overview.md](../../../../docs/02.policy/02.glossary-and-overview.md)
* 関連ポリシー：[docs/02.policy/06.agent-and-skills.md](../../../../docs/02.policy/06.agent-and-skills.md)
* リリース仕様：[docs/03.spec/08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md)
* 変更履歴：[CHANGELOG.md](../../../../CHANGELOG.md)
* 前回リリース記録：[v0.2.0 リリースチケット](../20261127-124457-ticket-release-v0-2-0-and-latest-branch/index.md)
