---
id: 20261219-031956-release-v0-5-1
title: AIco v0.5.1 リリース実施
status: done
created: 2026-12-19 03:19:56
updated: 2026-12-19 03:39:13
runbook: release-version
followups: []
---

# AIco v0.5.1 リリース実施

## 概要

[新バージョンリリース手順](../../runbook.md) に従い、AIco `v0.5.1`（PATCH アップデート、リリース日：`2026-12-19`）のリリース準備・ドッグフーディング自己適用・クロスプラットフォーム検証・タグ発行・`latest` ブランチ更新および公開ミラー反映確認を実施する。

- **対象バージョン・種別**：`0.5.1`（タグ `v0.5.1` / PATCH）
- **差分範囲**：`v0.5.0` 〜 `121263f`（[ルート .gitattributes の AIco マーカー管理とラッパー改行コード検証を導入する](../../../../04.tickets/archived/20261219-021629-ticket-manage-root-gitattributes-and-wrapper-eol/index.md) および関連議事録 [20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md](../../../../02.discussions/20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md) に基づく導入先ルート `.gitattributes` マーカー管理・`doctor.py` 一律検査・ガイド／テスト拡充、および本体 `AGENTS.md`・Runbook `tools/aico` 表記改訂）
- **マイグレーション要否**：不要（`schema_version: 1` 維持。導入先ルート `.gitattributes` の新規作成・末尾追記・マーカー内置換は `installer/install.py` および `installer/upgrade.py` Step 2e の標準処理で適用されるため、個別マイグレーションスクリプトは不要）

## ステップ実施状況

- **完了済み**：
  - 手順 1：実施記録作成（`20261219-031956-release-v0-5-1`）、`v0.5.0..HEAD`（`121263f`）差分棚卸し、`0.5.1`（PATCH・`2026-12-19`・マイグレーション不要・`schema_version: 1` 維持）確認
  - 手順 2：配布原本 3 箇所（`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py`）、`installer/migrations/README.md`、`CHANGELOG.md`（段階 2 版）を `v0.5.1` へ更新
  - 手順 3：Linux 事前自動テスト（**95/95 OK**・68.078s）、`diff -ru docs/04.user-guide template/management/01.manual` 差分ゼロ、一覧再生成・厳格診断通過後にリリース準備コミット（`cf7e3a4`：`chore: prepare release v0.5.1`）を作成
  - 手順 4：ドッグフーディング自己適用（`tools/aico update --source . --json`、`0.5.0` → `0.5.1`、ルート `.gitattributes` 既存ルール保持＋`# AICO:BEGIN`〜`# AICO:END` 追記・`AGENTS.md` マーカー内更新・`management/01.manual/`・`management/scripts/`・`management/aico-manifest.json` 更新）、厳格診断（`tools/aico doctor --strict` **`OK=9 / WARN=0 / ERROR=0`**）、自己適用後 Linux テスト（**95/95 OK**・68.220s）、Windows 11 実機検証（PowerShell `tools/aico doctor --strict`・`cmd.exe` `tools\aico doctor --strict` **`OK=9 / WARN=0 / ERROR=0`**、管理者権限 **95/95 OK**・429.909s、通常ユーザー権限 `gsudo -i Medium` 全 95 テスト **`OK (skipped=24)`**・425.808s）、`CHANGELOG.md` 実測値照合、自己適用コミット（`ea2603a`：`chore: self-apply AIco v0.5.1`）
  - 手順 5：注釈付きタグ `v0.5.1` 発行、`latest` ブランチ fast-forward 更新、`origin` へのプッシュ、および `origin`・公開ミラー（`https://github.com/sasaki819/AIco.git`）双方のハッシュ一致確認
  - 手順 6：本実施記録を `status: done` へ更新、`rebuild_indexes.py` および `tools/aico doctor --strict`（`OK=9 / WARN=0 / ERROR=0`）確認後に `main` へコミット・プッシュ（`v0.5.1` タグおよび `latest` ブランチは移動せず）
- **未完了**：なし
- **次に行うこと**：なし（AIco `v0.5.1` リリース完了）
- **判断理由**：全完了条件を満たし事前一括承認のもと完了確定

## 実行結果と添付

### 1. コミット・タグ・公開確認結果

- **リリース準備コミット**：`cf7e3a4`（`chore: prepare release v0.5.1`）
- **自己適用コミット**：`ea2603a5ca2ccef1539e37aeed284d06437b6419`（短縮 `ea2603a`、`chore: self-apply AIco v0.5.1`）
- **注釈付きタグ `v0.5.1`**：タグオブジェクト `c1f1fc51169d1cb7d6739c109c6839ad4691ec67`（参照先 `refs/tags/v0.5.1^{}`：`ea2603a5ca2ccef1539e37aeed284d06437b6419`）
- **`latest` ブランチ**：`ea2603a5ca2ccef1539e37aeed284d06437b6419`（fast-forward 更新、`latest` タグ未作成）
- **公開確認（`git ls-remote`）**：
  - `origin`：`refs/heads/main`・`refs/heads/latest` および `refs/tags/v0.5.1^{}` が `ea2603a5ca2ccef1539e37aeed284d06437b6419`、`refs/tags/v0.5.1` が `c1f1fc51169d1cb7d6739c109c6839ad4691ec67` と一致
  - 公開ミラー（`https://github.com/sasaki819/AIco.git`）：`refs/heads/main`・`refs/heads/latest` および `refs/tags/v0.5.1^{}` が `ea2603a5ca2ccef1539e37aeed284d06437b6419`、`refs/tags/v0.5.1` が `c1f1fc51169d1cb7d6739c109c6839ad4691ec67` と一致（初回プッシュ 15 秒後に反映一致を確認）

### 2. 検証環境ごとの実測結果

- **Linux（Python 3.13.18［`uv run`］/ システム `python3` 3.14.4 / `uv` 0.13.8 / Git 2.53.0）**：
  - 段階 2 事前テスト（`uv run -m unittest discover -s tests -v`）：**95/95 OK**（68.078s）
  - ガイド同期確認（`diff -ru docs/04.user-guide template/management/01.manual`）：差分ゼロ（終了コード `0`）
  - 段階 3 自己適用（`tools/aico update --source . --json`）：`0.5.0` → `0.5.1` 正常完了（ルート `.gitattributes` 既存 10 行保持のうえ末尾へ `# AICO:BEGIN`〜`# AICO:END` 追記、`AGENTS.md` マーカー内更新、`management/01.manual/`・`management/scripts/`・`management/aico-manifest.json` 更新）
  - 段階 3 厳格診断（`tools/aico doctor --strict --json`）：**`OK=9 / WARN=0 / ERROR=0`**（`CHANGELOG.md` 照合後も再確認）
  - 段階 3 自己適用後テスト（`uv run -m unittest discover -s tests -v`）：**95/95 OK**（68.220s）
- **Windows 11（PowerShell / `cmd.exe` / `core.autocrlf=true` / Python 3.15.2 / `uv` 0.13.10 / Git 2.56.1.windows.1）**：
  - 厳格診断：PowerShell `tools/aico doctor --strict --json` および `cmd.exe` `tools\aico doctor --strict --json` の双方で **`OK=9 / WARN=0 / ERROR=0`**
  - 管理者権限（`uv run -m unittest discover -s tests -v`）：**95/95 OK**（429.909s）
  - 通常ユーザー権限（`gsudo -i Medium uv run -m unittest discover -s tests -v`・開発者モード OFF）：全 95 テスト実行 **`OK (skipped=24)`**（425.808s、`subTest` を含む既知の `WinError 1314` シンボリックリンク作成権限スキップのみ）
  - 検証後のクリーン復元：検証用リポジトリを `main`（クリーン状態）へ戻し、一時バンドルファイルを削除済み

### 3. 未確認事項

- PowerShell 7（`pwsh`）実機実行
- macOS 実機での動作確認
- 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）すべてを横断したワーカー委譲・同期資産の網羅的実機確認

## 異常と引き継ぎ先

- なし
