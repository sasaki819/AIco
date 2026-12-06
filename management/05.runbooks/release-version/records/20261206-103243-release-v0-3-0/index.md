---
id: 20261206-103243-release-v0-3-0
title: AIco v0.3.0 リリース実施
status: done
created: 2026-12-06 10:32:43
updated: 2026-12-06 17:40:55
runbook: release-version
followups: []
---

# AIco v0.3.0 リリース実施

## 概要

[新バージョンリリース手順](../../runbook.md) に従い、AIco `v0.3.0`（MINOR アップデート、リリース日：`2026-12-06`）のリリース準備・独立レビュー・ドッグフーディング自己適用・クロスプラットフォーム検証・タグ発行・`latest` ブランチ更新および公開ミラー反映確認を実施した。

* **対象バージョン・種別**：`0.3.0`（タグ `v0.3.0` / MINOR）
* **差分範囲**：`v0.2.2` 〜 `4e4608a`（スキル別プロジェクト固有オーバーレイ自動注入機構、`optional_skills` 切替と `aico-write-markdown` 刷新、Antigravity ワーカー互換性改善、`AGENTS.md` コンパクト化、進行案内選択形式改善、`docs/01.tips/` 拡充）
* **マイグレーション要否**：不要（`schema_version: 1` 維持。旧版マニフェストの `optional_skills` 欠損補完および旧 `aico-markdown-write` 削除は `installer/upgrade.py` 標準機構で自動処理）

## ステップ実施状況

* **完了済み**：
  * 手順 1：実施記録作成・`v0.2.2..HEAD` 差分棚卸し・SemVer（`0.3.0` MINOR）およびマイグレーション不要判断の着手合意
  * 手順 2：配布原本 3 箇所（`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py`）、`installer/migrations/README.md`、`CHANGELOG.md` を `v0.3.0` へ更新
  * 手順 3：Linux 事前テスト（52/52 OK）、MINOR リリース必須の独立レビュー（[review/index.md](review/index.md)：指摘 3 件すべて採用・修正・独立再確認で `done`・新規指摘 0 件）、リリース準備コミット（`cc108e7`）
  * 手順 4：ドッグフーディング自己適用（`tools/aico.sh update --source . --json`、`0.2.2` → `0.3.0`）、厳格診断（`doctor --strict` `OK=9 / WARN=0 / ERROR=0`）、Linux テスト（52/52 OK）、Windows 11 実機テスト（管理者権限 52/52 OK・通常ユーザー権限 `gsudo -i Medium` 50 ok / 2 skipped・`tools\aico.bat doctor --strict` `OK=9 / WARN=0 / ERROR=0`）、`CHANGELOG.md` 実測値照合、自己適用コミット（`aaeb5a7`）
  * 手順 5：注釈付きタグ `v0.3.0` 発行、`latest` ブランチ更新、`origin` へのプッシュ、および `origin`・公開ミラー（`https://github.com/sasaki819/AIco.git`）双方のハッシュ一致確認
  * 手順 6：人間の最終完了承認を得て本実施記録を `status: done` へ更新、`rebuild_indexes.py` および `doctor --strict`（`OK=9 / WARN=0 / ERROR=0`）確認後に `main` へコミット・プッシュ
* **未完了**：なし
* **次に行うこと**：なし（AIco `v0.3.0` リリース完了）
* **判断理由**：全完了条件を満たし人間の最終承認を得たため完了確定

## 実行結果と添付

### 1. コミット・タグ・公開確認結果

* **リリース準備コミット**：`cc108e7`（`chore: prepare release v0.3.0`）
* **自己適用コミット**：`aaeb5a79f12cb8ad40f93ed24e4c37bff62294f9`（短縮 `aaeb5a7`、`chore: self-apply AIco v0.3.0`）
* **注釈付きタグ `v0.3.0`**：タグオブジェクト `9c54cb7915a246ed784377bdd98e1e635207a0c5`（参照先 `refs/tags/v0.3.0^{}`：`aaeb5a79f12cb8ad40f93ed24e4c37bff62294f9`）
* **`latest` ブランチ**：`aaeb5a79f12cb8ad40f93ed24e4c37bff62294f9`（fast-forward 更新、`latest` タグ未作成）
* **公開確認（`git ls-remote`）**：
  * `origin`：`refs/heads/latest`・`refs/tags/v0.3.0^{}` ともに `aaeb5a79f12cb8ad40f93ed24e4c37bff62294f9` と一致
  * 公開ミラー（`https://github.com/sasaki819/AIco.git`）：`refs/heads/latest`・`refs/tags/v0.3.0^{}` ともに `aaeb5a79f12cb8ad40f93ed24e4c37bff62294f9` と一致

### 2. 検証環境ごとの実測結果

* **Linux（Python 3.14.4 / `uv` 0.13.8 / Git 2.53.0）**
  * 段階 2 事前テスト（`uv run -m unittest discover -s tests -v`）：**52/52 OK**（28.869s）
  * 段階 3 自己適用（`tools/aico.sh update --source . --json`）：`0.2.2` → `0.3.0` 正常完了、`migrations: []`
  * 段階 3 厳格診断（`tools/aico.sh doctor --strict --json`）：**OK=9 / WARN=0 / ERROR=0**
  * 段階 3 自己適用後テスト（`uv run -m unittest discover -s tests -v`）：**52/52 OK**（28.636s）
* **Windows 11（PowerShell / `core.autocrlf=true` / Python 3.15.2 / `uv` 0.13.10 / Git 2.56.1.windows.1）**
  * 管理者権限（`uv run -m unittest discover -s tests -v`）：**52/52 OK**（198.347s）
  * 通常ユーザー権限（`gsudo -i Medium uv run -m unittest discover -s tests -v`・開発者モード OFF）：**50 ok / 2 skipped**（196.789s、既知のシンボリックリンク作成権限テスト 2 件のみスキップ）
  * 厳格診断（`tools\aico.bat doctor --strict --json`）：**OK=9 / WARN=0 / ERROR=0**
  * 検証後のクリーン復元：検証用リポジトリを `main` へ戻し、一時転送ファイル（バンドル・スクリプト）をすべて削除済み
* **独立レビュー結果**
  * [review/index.md](review/index.md)：Round 1 指摘 3 件（Major 1・Minor 2）をすべて採用・修正し、独立再確認で全件解消（`done`）・新規指摘 0 件

### 3. 未確認事項

* macOS 実機での動作確認
* 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）すべてを横断したワーカー委譲・同期資産の網羅的実機確認

## 異常と引き継ぎ先

異常および引き継ぎ事項なし（`followups: []`）。
