---
id: 20261216-003958-release-v0-4-0
title: AIco v0.4.0 リリース実施
status: done
created: 2026-12-16 00:39:58
updated: 2026-12-16 22:43:01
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
  - 手順 3：Linux 事前テスト（**81/81 OK**・51.477s）、MINOR リリース必須の独立レビュー（[review/index.md](review/index.md)：指摘 `minor` 3 件すべて採用・修正・独立再確認で `done`・新規指摘 0 件）、一覧再生成および厳格診断（`OK=9 / WARN=0 / ERROR=0`）、リリース準備コミット（`2288b2e`：`chore: prepare release v0.4.0`）
  - 手順 4：ドッグフーディング自己適用（`tools/aico.sh update --source . --json`、`0.3.0` → `0.4.0`）、厳格診断（`OK=9 / WARN=0 / ERROR=0`）、自己適用後 Linux テスト（**81/81 OK**・51.580s）、Windows 11 実機検証（`tools\aico.bat doctor --strict` `OK=9 / WARN=0 / ERROR=0`・管理者権限 **81/81 OK**・通常ユーザー権限 `gsudo -i Medium` 全 81 テスト実行 **`OK (skipped=19)`**）、`CHANGELOG.md` 実測値照合・再診断（`OK=9 / WARN=0 / ERROR=0`）、自己適用コミット（`af339a1`：`chore: self-apply AIco v0.4.0`）
  - 手順 5：注釈付きタグ `v0.4.0` 発行、`latest` ブランチ fast-forward 更新、`origin` へのプッシュ、および `origin`・公開ミラー（`https://github.com/sasaki819/AIco.git`）双方のハッシュ一致確認
  - 手順 6：人間の最終完了承認を得て本実施記録を `status: done` へ更新、`rebuild_indexes.py` および `doctor --strict`（`OK=9 / WARN=0 / ERROR=0`）確認後に `main` へコミット・プッシュ
- **未完了**：なし
- **次に行うこと**：なし（AIco `v0.4.0` リリース完了）
- **判断理由**：全完了条件を満たし人間の最終承認を得たため完了確定

## 実行結果と添付

### 1. コミット・タグ・公開確認結果

- **リリース準備コミット**：`2288b2e`（`chore: prepare release v0.4.0`）
- **自己適用コミット**：`af339a17e87d4a7ce1069b0ae5c7c1d7386f18df`（短縮 `af339a1`、`chore: self-apply AIco v0.4.0`）
- **注釈付きタグ `v0.4.0`**：タグオブジェクト `34714c7a3f3adc5ea49643dfb20109cf04372c53`（参照先 `refs/tags/v0.4.0^{}`：`af339a17e87d4a7ce1069b0ae5c7c1d7386f18df`）
- **`latest` ブランチ**：`af339a17e87d4a7ce1069b0ae5c7c1d7386f18df`（fast-forward 更新、`latest` タグ未作成）
- **公開確認（`git ls-remote`）**：
  - `origin`：`refs/heads/latest` および `refs/tags/v0.4.0^{}` が `af339a17e87d4a7ce1069b0ae5c7c1d7386f18df`、`refs/tags/v0.4.0` が `34714c7a3f3adc5ea49643dfb20109cf04372c53` と一致
  - 公開ミラー（`https://github.com/sasaki819/AIco.git`）：`refs/heads/latest` および `refs/tags/v0.4.0^{}` が `af339a17e87d4a7ce1069b0ae5c7c1d7386f18df`、`refs/tags/v0.4.0` が `34714c7a3f3adc5ea49643dfb20109cf04372c53` と一致

### 2. 検証環境ごとの実測結果

- **Linux（Python 3.13.18［`uv run`］/ システム `python3` 3.14.4 / `uv` 0.13.8 / Git 2.53.0）**
  - 初回手順 3.1（一時中断・解消済み）：切り戻し前の `v0.4.0` 準備状態で `tests/test_lifecycle.py` 2 件 FAIL（47.699s）を検知し、引き継ぎチケット [20261216-005313-ticket-decouple-lifecycle-tests-from-current-version](../../../../04.tickets/archived/20261216-005313-ticket-decouple-lifecycle-tests-from-current-version/index.md) にて修正・統合（`411b3a0`）
  - 段階 2 事前テスト（`uv run -m unittest discover -s tests -v`）：**81/81 OK**（51.477s）
  - 段階 3 自己適用（`tools/aico.sh update --source . --json`）：`0.3.0` → `0.4.0` 正常完了（`aico-write-markdown.md` 削除＋ディレクトリ展開・スクリプトコンパクト JSON 化等）
  - 段階 3 厳格診断（`tools/aico.sh doctor --strict --json`）：**OK=9 / WARN=0 / ERROR=0**（`CHANGELOG.md` 照合後も同結果を確認）
  - 段階 3 自己適用後テスト（`uv run -m unittest discover -s tests -v`）：**81/81 OK**（51.580s）
- **Windows 11（PowerShell / `core.autocrlf=true` / Python 3.15.2 / `uv` 0.13.10 / Git 2.56.1.windows.1）**
  - 厳格診断（`tools\aico.bat doctor --strict --json`）：**OK=9 / WARN=0 / ERROR=0**
  - 管理者権限（`uv run -m unittest discover -s tests -v`）：**81/81 OK**（313.906s）
  - 通常ユーザー権限（`gsudo -i Medium uv run -m unittest discover -s tests -v`・開発者モード OFF）：全 81 テスト実行 **`OK (skipped=19)`**（321.558s、`subTest` を含む既知の `WinError 1314` シンボリックリンク作成権限スキップのみ）
  - 検証後のクリーン復元：検証用リポジトリを `main`（クリーン状態）へ戻し、一時バンドルファイルを削除済み
- **独立レビュー結果**
  - [review/index.md](review/index.md)：Round 1 指摘 3 件（`minor` 3 件）をすべて採用・修正し、独立再確認で全件解消（`done`）・新規指摘 0 件（独立レビュアー環境でも `unittest` 81/81 OK・52.050s および `doctor --strict` `OK=9 / WARN=0 / ERROR=0` を確認）

### 3. 未確認事項

- macOS 実機での動作確認
- 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）すべてを横断したワーカー委譲・同期資産の網羅的実機確認

## 異常と引き継ぎ先

- **初回手順 3.1 で検知したテスト依存（解消済み）**：`template/management/aico-manifest.json` を `"0.4.0"` へ更新した際に顕在化した `tests/test_lifecycle.py` の現在版依存（2 件 FAIL・1 件偽陽性リスク）は、引き継ぎチケット [test_lifecycle.py のアップグレードテストを現在版 aico_version から独立させる（20261216-005313-ticket-decouple-lifecycle-tests-from-current-version）](../../../../04.tickets/archived/20261216-005313-ticket-decouple-lifecycle-tests-from-current-version/index.md) にて修正・`main` 統合完了済み（`status: done`、`411b3a0`）。その他の新規異常・残存引き継ぎ事項なし。
