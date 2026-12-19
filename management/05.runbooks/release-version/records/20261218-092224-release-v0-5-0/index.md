---
id: 20261218-092224-release-v0-5-0
title: AIco v0.5.0 リリース実施
status: done
created: 2026-12-18 09:22:24
updated: 2026-12-18 09:53:56
runbook: release-version
followups: []
---

# AIco v0.5.0 リリース実施

## 概要

[新バージョンリリース手順](../../runbook.md) に従い、AIco `v0.5.0`（MINOR アップデート、リリース日：`2026-12-18`）のリリース準備・独立レビュー・ドッグフーディング自己適用・クロスプラットフォーム検証・タグ発行・`latest` ブランチ更新および公開ミラー反映確認を実施する。

- **対象バージョン・種別**：`0.5.0`（タグ `v0.5.0` / MINOR）
- **差分範囲**：`v0.4.0` 〜 `3c5a1d9`（[人用ラッパーを tools/aico と tools/aico.bat へ統一し既存 aico.sh から移行する](../../../../04.tickets/archived/20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint/index.md) および関連議事録 [20261216-225552-discussion-unified-cli-entrypoint.md](../../../../02.discussions/20261216-225552-discussion-unified-cli-entrypoint.md) に基づく `tools/aico` ＋ `tools/aico.bat` 統一、WindowsApps `python3.exe` スタブ回避、既存 `tools/aico.sh` 自動削除と安全ガード強化、`.gitattributes`・仕様書・ガイド・自動テスト拡充）
- **マイグレーション要否**：不要（`schema_version: 1` 維持。新規導入時の `tools/aico` 配置は `installer/install.py`、既存導入先への `tools/aico` 配置・更新および旧 `tools/aico.sh` の自動削除は `installer/upgrade.py` Step 2d の標準処理で対応するため、個別マイグレーションスクリプトは不要）

## ステップ実施状況

- **完了済み**：
  - 手順 1：実施記録作成（`20261218-092224-release-v0-5-0`）、`v0.4.0..HEAD`（`3c5a1d9`）差分棚卸し、SemVer（`0.5.0` MINOR・`2026-12-18`）およびマイグレーション不要・`schema_version: 1` 維持の着手合意
  - 手順 2：配布原本 3 箇所（`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py`）、`installer/migrations/README.md`、`CHANGELOG.md` を `v0.5.0` へ更新
  - 手順 3：Linux 事前自動テスト（**88/88 OK**・59.987s）、`diff -ru docs/04.user-guide template/management/01.manual` 差分ゼロ、独立レビュー（[review/index.md](review/index.md)：Round 1 指摘 **0 件**）、一覧再生成および厳格診断（`OK=9 / WARN=0 / ERROR=0`）、リリース準備コミット（`e83eb3e`：`chore: prepare release v0.5.0`）
  - 手順 4：ドッグフーディング自己適用（`tools/aico.sh update --source . --json`、`0.4.0` → `0.5.0`、`tools/aico` 配置・旧 `tools/aico.sh` 自動削除）、厳格診断（`tools/aico doctor --strict` **`OK=9 / WARN=0 / ERROR=0`**）、自己適用後 Linux テスト（**88/88 OK**・59.565s）、Windows 11 実機検証（PowerShell `tools/aico doctor --strict` および `cmd.exe` `tools\aico doctor --strict` **`OK=9 / WARN=0 / ERROR=0`**、管理者権限 **88/88 OK**・372.845s、通常ユーザー権限 `gsudo -i Medium` 全 88 テスト実行 **`OK (skipped=21)`**・355.261s）、`CHANGELOG.md` 実測値照合・再診断、自己適用コミット（`6784136`：`chore: self-apply AIco v0.5.0`）
  - 手順 5：注釈付きタグ `v0.5.0` 発行、`latest` ブランチ fast-forward 更新、`origin` へのプッシュ、および `origin`・公開ミラー（`https://github.com/sasaki819/AIco.git`）双方のハッシュ一致確認
  - 手順 6：人間の最終完了承認を得て本実施記録を `status: done` へ更新、`rebuild_indexes.py` および `tools/aico doctor --strict`（`OK=9 / WARN=0 / ERROR=0`）確認後に `main` へコミット・プッシュ
- **未完了**：なし
- **次に行うこと**：なし（AIco `v0.5.0` リリース完了）
- **判断理由**：全完了条件を満たし人間の最終承認を得たため完了確定

## 実行結果と添付

### 1. コミット・タグ・公開確認結果

- **リリース準備コミット**：`e83eb3e`（`chore: prepare release v0.5.0`）
- **自己適用コミット**：`6784136c36a817b9c7ea960e1a09aa56f6288167`（短縮 `6784136`、`chore: self-apply AIco v0.5.0`）
- **注釈付きタグ `v0.5.0`**：タグオブジェクト `cdbfe948bd5e7404b079e88488f50bfb20fd8500`（参照先 `refs/tags/v0.5.0^{}`：`6784136c36a817b9c7ea960e1a09aa56f6288167`）
- **`latest` ブランチ**：`6784136c36a817b9c7ea960e1a09aa56f6288167`（fast-forward 更新、`latest` タグ未作成）
- **公開確認（`git ls-remote`）**：
  - `origin`：`refs/heads/latest` および `refs/tags/v0.5.0^{}` が `6784136c36a817b9c7ea960e1a09aa56f6288167`、`refs/tags/v0.5.0` が `cdbfe948bd5e7404b079e88488f50bfb20fd8500` と一致
  - 公開ミラー（`https://github.com/sasaki819/AIco.git`）：`refs/heads/latest` および `refs/tags/v0.5.0^{}` が `6784136c36a817b9c7ea960e1a09aa56f6288167`、`refs/tags/v0.5.0` が `cdbfe948bd5e7404b079e88488f50bfb20fd8500` と一致

### 2. 検証環境ごとの実測結果

- **Linux（Python 3.13.18［`uv run`］/ システム `python3` 3.14.4 / `uv` 0.13.8 / Git 2.53.0）**
  - 段階 2 事前テスト（`uv run -m unittest discover -s tests -v`）：**88/88 OK**（59.987s）
  - ガイド同期確認（`diff -ru docs/04.user-guide template/management/01.manual`）：差分ゼロ（終了コード `0`）
  - 段階 3 自己適用（`tools/aico.sh update --source . --json`）：`0.4.0` → `0.5.0` 正常完了（`AGENTS.md` マーカー内・`management/01.manual/`・`management/scripts/`・`tools/aico` 配置・旧 `tools/aico.sh` 自動削除・`management/aico-manifest.json` のみ更新、`AGENTS.md` マーカー外および導入先設定は維持）
  - 段階 3 厳格診断（`tools/aico doctor --strict --json`）：**`OK=9 / WARN=0 / ERROR=0`**（`CHANGELOG.md` 照合後も再確認）
  - 段階 3 自己適用後テスト（`uv run -m unittest discover -s tests -v`）：**88/88 OK**（59.565s）
- **Windows 11（PowerShell / `core.autocrlf=true` / Python 3.15.2 / `uv` 0.13.10 / Git 2.56.1.windows.1）**
  - ラッパー・厳格診断：`tools\aico`・`tools\aico.bat` 配置および `tools\aico.sh` 不在を確認し、PowerShell `tools/aico doctor --strict --json` および `cmd.exe` `tools\aico doctor --strict --json` の双方で **`OK=9 / WARN=0 / ERROR=0`**
  - 管理者権限（`uv run -m unittest discover -s tests -v`）：**88/88 OK**（372.845s）
  - 通常ユーザー権限（`gsudo -i Medium uv run -m unittest discover -s tests -v`・開発者モード OFF）：全 88 テスト実行 **`OK (skipped=21)`**（355.261s、`subTest` を含む既知の `WinError 1314` シンボリックリンク作成権限スキップのみ）
  - 検証後のクリーン復元：検証用リポジトリを `main`（クリーン状態）へ戻し、一時バンドルファイルを削除済み
- **独立レビュー結果**
  - [review/index.md](review/index.md)：Round 1 指摘 **0 件**（`critical: 0 / major: 0 / minor: 0`）。独立レビュアー環境（Linux / `python3` 3.14.4 / `uv` 0.13.8［`uv run` Python 3.13.18］ / `git` 2.53.0）でも `unittest` **88/88 OK**（60.340s）・`tools/aico.sh doctor --strict` **`OK=9 / WARN=0 / ERROR=0`**・ガイド差分ゼロを確認済み

### 3. 未確認事項

- PowerShell 7（`pwsh`）実機実行および Windows 実機での `py.exe` ランチャー単体起動（検証環境に `py.exe` 非導入のため、模擬テストおよび実機 `python.exe` フォールバックで確認）
- macOS 実機での動作確認
- 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）すべてを横断したワーカー委譲・同期資産の網羅的実機確認

## 異常と引き継ぎ先

- なし
