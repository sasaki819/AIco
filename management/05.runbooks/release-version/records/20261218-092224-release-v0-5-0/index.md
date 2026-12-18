---
id: 20261218-092224-release-v0-5-0
title: AIco v0.5.0 リリース実施
status: in-progress
created: 2026-12-18 09:22:24
updated: 2026-12-18 09:29:10
runbook: release-version
followups: []
---

# AIco v0.5.0 リリース実施

## 概要

[新バージョンリリース手順](../../runbook.md) に従い、AIco `v0.5.0`（MINOR アップデート、リリース日：`2026-12-18`）のリリース準備・独立レビュー・ドッグフーディング自己適用・クロスプラットフォーム検証・タグ発行・`latest` ブランチ更新および公開ミラー反映確認を実施する。

- **対象バージョン・種別**：`0.5.0`（タグ `v0.5.0` / MINOR）
- **差分範囲**：`v0.4.0` 〜 `3c5a1d9`（[人用ラッパーを tools/aico と tools/aico.bat へ統一し既存 aico.sh から移行する](../../../../04.tickets/20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint/index.md) および関連議事録 [20261216-225552-discussion-unified-cli-entrypoint.md](../../../../02.discussions/20261216-225552-discussion-unified-cli-entrypoint.md) に基づく `tools/aico` ＋ `tools/aico.bat` 統一、WindowsApps `python3.exe` スタブ回避、既存 `tools/aico.sh` 自動削除と安全ガード強化、`.gitattributes`・仕様書・ガイド・自動テスト拡充）
- **マイグレーション要否**：不要（`schema_version: 1` 維持。新規導入時の `tools/aico` 配置は `installer/install.py`、既存導入先への `tools/aico` 配置・更新および旧 `tools/aico.sh` の自動削除は `installer/upgrade.py` Step 2d の標準処理で対応するため、個別マイグレーションスクリプトは不要）

## ステップ実施状況

- **完了済み**：
  - 手順 1：実施記録作成（`20261218-092224-release-v0-5-0`）、`v0.4.0..HEAD`（`3c5a1d9`）差分棚卸し、SemVer（`0.5.0` MINOR・`2026-12-18`）およびマイグレーション不要・`schema_version: 1` 維持の着手合意
  - 手順 2：配布原本 3 箇所（`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py`）、`installer/migrations/README.md`、`CHANGELOG.md` を `v0.5.0` へ更新
  - 手順 3.1：Linux 事前自動テスト（**88/88 OK**・59.987s）、`diff -ru docs/04.user-guide template/management/01.manual` 差分ゼロ、`tools/aico.sh doctor --strict`（**OK=9 / WARN=0 / ERROR=0**）を確認
  - 手順 3.2：MINOR リリース必須の独立レビュー（[review/index.md](review/index.md)：Round 1 指摘 **0 件**［critical: 0 / major: 0 / minor: 0］）を完了
  - 手順 3.3：一覧再生成（`rebuild_indexes.py`）および厳格診断（`OK=9 / WARN=0 / ERROR=0`）を実行
- **未完了**：
  - 手順 3.4：人間の承認後のリリース準備コミット（`chore: prepare release v0.5.0`）
  - 手順 4：ドッグフーディング自己適用およびクロスプラットフォーム検証
  - 手順 5：タグ発行・`latest` ブランチ更新・公開確認
  - 手順 6：実施記録の完了確定と一覧再生成
- **次に行うこと**：人間承認を得て手順 3.4 のリリース準備コミット（`chore: prepare release v0.5.0`）を作成し、手順 4（自己適用・クロスプラットフォーム検証）へ進む
- **判断理由**：手順 3.1〜3.3 および独立レビュー（指摘 0 件）がすべて通過し、手順 3.4 コミットの人間承認待ち状態となったため

## 実行結果と添付

### 1. 検証環境ごとの実測結果

- **Linux（Python 3.13.18［`uv run`］/ システム `python3` 3.14.4 / `uv` 0.13.8 / Git 2.53.0）**
  - 段階 2 事前テスト（`uv run -m unittest discover -s tests -v`）：**88/88 OK**（59.987s）
  - ガイド同期確認（`diff -ru docs/04.user-guide template/management/01.manual`）：差分ゼロ（終了コード `0`）
  - 事前厳格診断（`tools/aico.sh doctor --strict --json`）：**OK=9 / WARN=0 / ERROR=0**
- **独立レビュー結果**
  - [review/index.md](review/index.md)：Round 1 指摘 **0 件**（critical: 0 / major: 0 / minor: 0）。独立レビュアー環境（Linux / `python3` 3.14.4 / `uv` 0.13.8［`uv run` Python 3.13.18］ / `git` 2.53.0）でも `unittest` **88/88 OK**（60.340s）、`tools/aico.sh doctor --strict` **`OK=9 / WARN=0 / ERROR=0`**、`diff -ru docs/04.user-guide template/management/01.manual` 終了コード `0` を確認

### 2. 未確認事項

- 手順 3.4〜6（準備コミット・段階 3 自己適用および自己適用後テスト/`v0.5.0` 版 `doctor`・Windows 11 実機検証・タグ/`latest` 公開確認・完了確定）
- PowerShell 7（`pwsh`）実機実行および Windows 実機での `py.exe` ランチャー単体起動
- macOS 実機での動作確認
- 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）すべてを横断したワーカー委譲・同期資産の網羅的実機確認

## 異常と引き継ぎ先

- なし
