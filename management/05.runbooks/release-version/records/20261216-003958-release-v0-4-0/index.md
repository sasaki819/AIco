---
id: 20261216-003958-release-v0-4-0
title: AIco v0.4.0 リリース実施
status: in-progress
created: 2026-12-16 00:39:58
updated: 2026-12-16 21:39:27
runbook: release-version
followups:
  - 20261216-005313-ticket-decouple-lifecycle-tests-from-current-version
---

# AIco v0.4.0 リリース実施

## 概要

[新バージョンリリース手順](../../runbook.md) に従い、AIco `v0.4.0`（MINOR アップデート、リリース日：`2026-12-16`）のリリース準備・独立レビュー・ドッグフーディング自己適用・クロスプラットフォーム検証・タグ発行・`latest` ブランチ更新および公開ミラー反映確認を実施する。

- **対象バージョン・種別**：`0.4.0`（タグ `v0.4.0` / MINOR）
- **差分範囲**：`v0.3.0` 〜 `411b3a0`（スキル共通ポリシーの 3 層分担・セッションリセット導線・開始時確認整理、`aico-write-markdown` の `references/` 分離とディレクトリ型オプショナルスキル対応、スクリプト `--json` 出力のコンパクト化と出力スリム化、Markdown 箇条書き記号のハイフン（`- `）統一、`docs/01.tips/ai-agent-tips.md` 加筆・書式整備、`tests/test_lifecycle.py` の現在版バージョン独立化）
- **マイグレーション要否**：不要（`schema_version: 1` 維持。旧単一ファイル型 `aico-write-markdown.md` の新ディレクトリ構成への移行は `installer/upgrade.py` の標準同期処理で自動対応し、`doctor.py`・`ticket_status.py` は既存記録の `* [ ]` 後方互換を維持）

## ステップ実施状況

- **完了済み**：
  - 手順 1：実施記録作成・差分棚卸し・SemVer（`0.4.0` MINOR）およびマイグレーション不要判断の着手合意
  - 手順 2（再実施）：引き継ぎチケット統合後（`411b3a0`）に配布原本 3 箇所（`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py`）、`installer/migrations/README.md`、`CHANGELOG.md` を `v0.4.0` へ更新
  - 手順 3.1（再実施）：Linux 事前テスト（`uv run -m unittest discover -s tests -v`）にて全 **81/81 OK**（51.477s）を確認
  - 手順 3.2（完了）：独立ワーカー（`worker-high`）によるリリースレビュー指摘 3 件（`minor` 3 件）をすべて採用・修正し、独立再確認で全件解消（`done`）・新規指摘 0 件（[review/index.md](review/index.md)）
  - 手順 3.3（完了）：全体一覧再生成（`rebuild_indexes.py`）および厳格診断（`doctor --strict` `OK=9 / WARN=0 / ERROR=0`）通過を確認
- **未完了**：手順 3.4（リリース準備コミット）〜手順 6（自己適用・クロスプラットフォーム検証・タグ発行および公開確認・完了確定）
- **次に行うこと**：人間の承認を得て手順 3.4 リリース準備コミット（例：`chore: prepare release v0.4.0`）を作成し、手順 4（自己適用・Linux／Windows 11 実機検証）へ進む
- **判断理由**：初回手順 3.1 で検知したテスト側ハードコードを引き継ぎチケット [20261216-005313-ticket-decouple-lifecycle-tests-from-current-version](../../../../04.tickets/20261216-005313-ticket-decouple-lifecycle-tests-from-current-version/index.md) にて解決・統合したため、本 Runbook の手順 2 から再開し全 81 件通過を確認した

## 実行結果と添付

- **初回手順 3.1（一時中断・解消済み）**：切り戻し前の `v0.4.0` 準備状態で `tests/test_lifecycle.py` の 2 件 FAIL（47.699s）を検知し、人間合意のもと準備 5 ファイルを切り戻して [20261216-005313-ticket-decouple-lifecycle-tests-from-current-version](../../../../04.tickets/20261216-005313-ticket-decouple-lifecycle-tests-from-current-version/index.md) へ引き継ぎ・完了統合済み（`411b3a0`）
- **再開後の Linux 事前テスト（手順 3.1、Python 3.13.18［`uv run`］/ システム `python3` 3.14.4 / `uv` 0.13.8 / Git 2.53.0）**：**81/81 OK**（51.477s）

## 異常と引き継ぎ先

- **異常内容（解消済み）**：初回手順 3.1 にて `template/management/aico-manifest.json` を `"0.4.0"` へ更新した際、`tests/test_lifecycle.py` の現在版依存テスト 2 件がダウングレード拒否エラーで失敗（および負系 1 件の偽陽性リスク）を検知した。
- **引き継ぎ先（完了統合済み）**：[test_lifecycle.py のアップグレードテストを現在版 aico_version から独立させる（20261216-005313-ticket-decouple-lifecycle-tests-from-current-version）](../../../../04.tickets/20261216-005313-ticket-decouple-lifecycle-tests-from-current-version/index.md)（`status: done`、`411b3a0` で `main` 統合完了）
