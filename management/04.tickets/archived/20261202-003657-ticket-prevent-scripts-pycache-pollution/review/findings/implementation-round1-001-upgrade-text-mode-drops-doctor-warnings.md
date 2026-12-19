---
id: implementation-round1-001-upgrade-text-mode-drops-doctor-warnings
title: installer/upgrade.py のテキスト出力モードで Step 5（doctor.py）の WARN が出力されない
status: done
created: 2026-12-03 01:01:39
updated: 2026-12-03 01:31:34
severity: minor
reviewer: worker-middle
---

# installer/upgrade.py のテキスト出力モードで Step 5（doctor.py）の WARN が出力されない

## 対象

* ファイル：[installer/upgrade.py](../../../../../../installer/upgrade.py)（93〜122 行目 `_emit`、658〜663 行目 `doctor.py` 警告収集、730〜754 行目テキスト出力呼び出し）
* 比較基点：`beae9f9`（作業ツリー上の未コミット変更一式）

## 指摘内容と根拠

* `installer/upgrade.py` は Step 5 で `doctor.py --json` を実行し、`doc_payload.get("warnings", [])`（本チケットで追加した追跡済みバイトコードキャッシュの `WARN` を含む）および `doctor_summary` を収集して `_emit(..., status="warn" if warnings else "ok", warnings=warnings)` を呼び出している（658〜663 行目、746〜754 行目）。
* しかし `_emit()` は `as_json=False`（利用者が `tools/aico.sh update` / `tools\aico.bat update` を通常実行するテキスト出力モード）において `text` のみを出力し、`warnings` を一切出力していない（118〜122 行目）。また `msg` にも `doctor_summary` や警告内容が含まれていない（730〜744 行目）。
* [08.adoption-and-migration.md](../../../../../../docs/03.spec/08.adoption-and-migration.md) 5.2 節 Step 5 は「最新版の `doctor.py` を実行し、...確認して結果を報告する」と定めており、`template/management/scripts/init.py` ではテキストモードでも `doctor` 診断結果と警告一覧を出力している。
* 既存導入先（`v0.2.0` / `v0.2.1`）で既に `.pyc` が Git 追跡されている状態で `tools/aico.sh update` を実行した場合、テキストモード出力では `アップデート完了` のみ表示されて警告が黙殺される。
* **推奨修正案**：`installer/upgrade.py` のテキスト出力モード（`as_json=False`）で `doctor_summary` および `warnings`（`WARN: ...`）を出力するようにし、`tests/test_lifecycle.py` でテキスト出力での警告表示を検証する（または `v0.1.0` 由来の既存仕様課題として別チケット化する）。

## 採否判断（人間選別）

採用（`in-progress`）：`v0.2.0` / `v0.2.1` から `v0.2.2` へアップデートした既存導入先が `tools/aico.{sh,bat} update` の通常テキスト出力だけで追跡済み `.pyc` に対する `doctor` 警告および修復コマンドを確実に確認できるようにするため、本チケット内で修正する。

## 修正内容

* **関連コミット**：作業ツリー上の未コミット変更（比較基点 `beae9f9`、独立再確認後にコミット予定）
* **修正概要**
  * [installer/upgrade.py](../../../../../../installer/upgrade.py)：
    * `_run_upgrade()` の Step 5 で `doc_payload["data"]["checks"]` から `level == "WARN"` の `remediation` を `warn_remediations` として収集して返却するよう拡張した（`--json` 出力の `data` スキーマは従来と同一のまま維持）。
    * `main()` のテキスト出力組み立て処理で、`doctor` 診断サマリー（`doctor 診断結果: OK=..., WARN=..., ERROR=...`）および警告一覧（`警告（N件）:` と `  - <警告> -> <修復手順>`）を出力するよう修正した。
  * [tests/test_lifecycle.py](../../../../../../tests/test_lifecycle.py)：
    * `test_install_and_upgrade_deploy_scripts_gitignore_without_root_gitignore_or_pycache` に、JSON モードでの `status == "warn"` / `warnings` 検証に加え、通常テキスト出力モード（`tools/aico.{sh,bat} update --source <src_new>`）での `doctor 診断結果:`・`WARN=1, ERROR=0`・`警告（1件）:`・`バイトコードキャッシュ`・`git rm -r --cached management/scripts/_lib/__pycache__` 表示検証、および追跡解除後の `WARN=0, ERROR=0`・警告ブロック非表示検証を追加した。
  * [CHANGELOG.md](../../../../../../CHANGELOG.md)：
    * `v0.2.2` の変更内容に `installer/upgrade.py` のテキスト出力モードでの `doctor` 診断サマリー・警告・修復案内出力を追記した。
* **検証結果**
  * Linux（Python 3.14.4 / `uv` 0.13.8）：`uv run -m unittest discover -s tests -v` 40/40 OK、`uv run management/scripts/doctor.py --json` `OK=9 / WARN=0 / ERROR=0`。
  * Windows 11 VM での修正反映後テストは、マージ・自己適用後の最終クロスプラットフォーム検証（AC 6）で実施予定。

## 独立再確認結果

* **判定**：解消（`done`）
* **新規発見問題**：なし
* **確認根拠（独立コンテキスト実物照合）**
  * [doctor.py](../../../../../../template/management/scripts/doctor.py) の `warn_msgs` 生成形式（`f"[{c['category']}] {c['message']}"`）と [installer/upgrade.py](../../../../../../installer/upgrade.py) `_run_upgrade()` Step 5 の `warn_remediations` 紐づけキーが完全一致していることを確認。
  * [installer/upgrade.py](../../../../../../installer/upgrade.py) `main()` のテキスト出力モードで `doctor 診断結果`・`警告（N件）:`・`-> <remediation>`（および `remediation` なし・`--dry-run` 時の安全分岐）が適切に出力され、`--json` スキーマを破壊していないこと、および [update.py](../../../../../../template/management/scripts/update.py) の `_delegate()` で標準出力がそのまま呼び出し元へ伝播することを確認。
  * [tests/test_lifecycle.py](../../../../../../tests/test_lifecycle.py) の追加テストで JSON モード（`status == "warn"` / `warnings`）、テキストモード追跡残存時（`WARN=1, ERROR=0`・`警告（1件）:`・修復コマンド）、追跡解除後（`WARN=0, ERROR=0`・警告ブロック非表示）が網羅的に検証されていること、および [CHANGELOG.md](../../../../../../CHANGELOG.md)・本指摘ファイルの整合性と規約適合を確認。
* **実行環境**：独立コンテキストの読み取り専用ワーカーによる対象ファイル実物照合（親セッションの Linux Python 3.14.4 / `uv` 0.13.8 で 40/40 OK・`doctor` `OK=9 / WARN=0 / ERROR=0` 確認済み）
* **未確認事項**：独立ワーカー上でのコマンド直接実行（サンドボックス接続制約のため静的照合で実施）、本修正反映後の Windows 11 VM 検証（AC 6 のマージ・自己適用後検証で実施予定）、macOS 実機検証
