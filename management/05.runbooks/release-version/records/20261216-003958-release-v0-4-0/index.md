---
id: 20261216-003958-release-v0-4-0
title: AIco v0.4.0 リリース実施
status: in-progress
created: 2026-12-16 00:39:58
updated: 2026-12-16 00:53:13
runbook: release-version
followups:
  - 20261216-005313-ticket-decouple-lifecycle-tests-from-current-version
---

# AIco v0.4.0 リリース実施

## 概要

[新バージョンリリース手順](../../runbook.md) に従い、AIco `v0.4.0`（MINOR アップデート、リリース日：`2026-12-16`）のリリース準備・独立レビュー・ドッグフーディング自己適用・クロスプラットフォーム検証・タグ発行・`latest` ブランチ更新および公開ミラー反映確認を実施する。

- **対象バージョン・種別**：`0.4.0`（タグ `v0.4.0` / MINOR）
- **差分範囲**：`v0.3.0` 〜 `a5ab59c`（スキル共通ポリシーの 3 層分担・セッションリセット導線・開始時確認整理、`aico-write-markdown` の `references/` 分離とディレクトリ型オプショナルスキル対応、スクリプト `--json` 出力のコンパクト化と出力スリム化、Markdown 箇条書き記号のハイフン（`- `）統一、`docs/01.tips/ai-agent-tips.md` 加筆・修正）
- **マイグレーション要否**：不要（`schema_version: 1` 維持。旧単一ファイル型 `aico-write-markdown.md` の新ディレクトリ構成への移行は `installer/upgrade.py` の標準同期処理で自動対応し、`doctor.py`・`ticket_status.py` は既存記録の `* [ ]` 後方互換を維持）

## ステップ実施状況

- **完了済み**：
  - 手順 1：実施記録作成・`v0.3.0..a5ab59c` 差分棚卸し・SemVer（`0.4.0` MINOR）およびマイグレーション不要判断の着手合意
  - 手順 2：リリース準備 5 ファイル更新（一時中断に伴い後に切り戻し済み）
  - 手順 3.1（検知・中断）：Linux 事前テスト（`uv run -m unittest discover -s tests -v`）にて 81 件中 2 件の FAIL（79 件 OK、47.699s）を検知
- **未完了**：手順 2〜6（引き継ぎチケット完了後に手順 2 から再開予定）
- **次に行うこと**：引き継ぎ先チケット [20261216-005313-ticket-decouple-lifecycle-tests-from-current-version](../../../../04.tickets/20261216-005313-ticket-decouple-lifecycle-tests-from-current-version/index.md) の修正・`main` 統合後、本実施記録を再開して手順 2 からやり直す
- **判断理由**：[新バージョンリリース手順](../../runbook.md) の「異常時の対応」に基づき、本手順内で直接テストコードを改修せず、準備 5 ファイル差分を `git checkout` で切り戻したうえで `in-progress` のまま一時中断・別チケットへ引き継ぐ合意を人間から得たため

## 実行結果と添付

- **Linux 事前テスト（手順 3.1、切り戻し前、`v0.4.0` 準備状態、Python 3.13.18 / `uv` 0.13.8 / Git 2.53.0）**：**79 ok / 2 FAIL**（47.699s）
  - FAIL 1：`test_optional_skills_install_upgrade_legacy_migration_and_dry_run`（`tests/test_lifecycle.py` 行 1230/1239、`現在: v0.4.0, 目標: v0.3.0` によるダウングレード拒否）
  - FAIL 2：`test_upgrade_protects_custom_skills_base_compares_core_and_reinjects_overlay`（`tests/test_lifecycle.py` 行 1342/1362、`現在: v0.4.0, 目標: v0.3.0` によるダウングレード拒否）
- **準備差分の切り戻し**：人間合意のもと `CHANGELOG.md`・`installer/install.py`・`installer/migrations/README.md`・`installer/upgrade.py`・`template/management/aico-manifest.json` を `git checkout` で元の `main` 状態へ復元済み（`status: in-progress` で保持）

## 異常と引き継ぎ先

- **異常内容**：`template/management/aico-manifest.json` の `aico_version` を `"0.4.0"` へ更新したところ、`tests/test_lifecycle.py` 内のアップグレードテストが `REPO_ROOT` 由来の初期環境（`0.4.0`）からハードコードされた `version="0.3.0"` へ更新しようとしてダウングレード禁止エラーで失敗した（同じ構造で偽陽性リスクのある `test_upgrade_rejects_explicit_null_optional_skills` も合わせて改修対象）。
- **引き継ぎ先**：[test_lifecycle.py のアップグレードテストを現在版 aico_version から独立させる（20261216-005313-ticket-decouple-lifecycle-tests-from-current-version）](../../../../04.tickets/20261216-005313-ticket-decouple-lifecycle-tests-from-current-version/index.md)
