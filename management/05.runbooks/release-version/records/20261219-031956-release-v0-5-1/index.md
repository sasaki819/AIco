---
id: 20261219-031956-release-v0-5-1
title: AIco v0.5.1 リリース実施
status: in-progress
created: 2026-12-19 03:19:56
updated: 2026-12-19 03:19:56
runbook: release-version
followups: []
---

# AIco v0.5.1 リリース実施

## 概要

[新バージョンリリース手順](../../runbook.md) に従い、AIco `v0.5.1`（PATCH アップデート、リリース日：`2026-12-19`）のリリース準備・ドッグフーディング自己適用・クロスプラットフォーム検証・タグ発行・`latest` ブランチ更新および公開ミラー反映確認を実施する。

- **対象バージョン・種別**：`0.5.1`（タグ `v0.5.1` / PATCH）
- **差分範囲**：`v0.5.0` 〜 `121263f`（[ルート .gitattributes の AIco マーカー管理とラッパー改行コード検証を導入する](../../../../04.tickets/20261219-021629-ticket-manage-root-gitattributes-and-wrapper-eol/index.md) および関連議事録 [20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md](../../../../02.discussions/20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md) に基づく導入先ルート `.gitattributes` マーカー管理・`doctor.py` 一律検査・ガイド／テスト拡充、および本体 `AGENTS.md`・Runbook `tools/aico` 表記改訂）
- **マイグレーション要否**：不要（`schema_version: 1` 維持。導入先ルート `.gitattributes` の新規作成・末尾追記・マーカー内置換は `installer/install.py` および `installer/upgrade.py` Step 2e の標準処理で適用されるため、個別マイグレーションスクリプトは不要）

## ステップ実施状況

- **完了済み**：
  - 手順 1：実施記録作成（`20261219-031956-release-v0-5-1`）、`v0.5.0..HEAD`（`121263f`）差分棚卸し、`0.5.1`（PATCH・`2026-12-19`・マイグレーション不要・`schema_version: 1` 維持）確認
  - 手順 2：配布原本 3 箇所（`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py`）、`installer/migrations/README.md`、`CHANGELOG.md`（段階 2 版）を `v0.5.1` へ更新
  - 手順 3：Linux 事前自動テスト（**95/95 OK**・68.078s）、`diff -ru docs/04.user-guide template/management/01.manual` 差分ゼロ、一覧再生成・厳格診断通過後に `chore: prepare release v0.5.1` コミットを作成
- **未完了**：手順 4（自己適用・クロスプラットフォーム検証・自己適用コミット）〜手順 6（完了確定）
- **次に行うこと**：`tools/aico update --source . --json` で AIco 本体運営領域へ `v0.5.1` を自己適用する
- **判断理由**：`v0.5.1` は PATCH リリースであり、直前の実装チケットで独立レビュー・再レビューが完了済みのため手順 3 の追加独立レビューは省略

## 実行結果と添付

### 1. 事前検証（段階 2）

- **Linux（Python 3.13.18［`uv run`］/ システム `python3` 3.14.4 / `uv` 0.13.8 / Git 2.53.0）**：
  - 事前自動テスト（`uv run -m unittest discover -s tests -v`）：**95/95 OK**（68.078s）
  - ガイド同期確認（`diff -ru docs/04.user-guide template/management/01.manual`）：差分ゼロ（終了コード `0`）

## 異常と引き継ぎ先

- なし
