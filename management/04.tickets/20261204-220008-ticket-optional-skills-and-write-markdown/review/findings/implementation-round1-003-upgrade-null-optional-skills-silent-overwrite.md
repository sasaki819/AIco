---
id: implementation-round1-003-upgrade-null-optional-skills-silent-overwrite
title: "upgrade.py が明示的な optional_skills: null をエラー検出せず暗黙補完する"
status: done
created: 2026-12-05 01:21:19
updated: 2026-12-05 11:02:09
severity: minor
reviewer: worker-middle (inherit/research)
---

# upgrade.py が明示的な optional_skills: null をエラー検出せず暗黙補完する

## 対象

* **ファイル**：`installer/upgrade.py`（L617-628）
* **比較基点**：`655550f`

## 指摘内容と根拠

`template/management/scripts/_lib/manifest.py` の `resolve_optional_skills()`（L193）および `tests/test_lib.py` では、キー未記載（`"optional_skills" not in manifest`）を後方互換で全 `true` とする一方、明示的な `"optional_skills": null` はスキーマ違反 `ERROR` としている。  
しかし `installer/upgrade.py` L618-620 は `cur_opt = updated_manifest.get("optional_skills"); if cur_opt is None:` と判定しているため、明示的に `null` が記載された不正マニフェストも旧版未記載と区別せず全 `true` で暗黙上書きしてしまう。

**推奨修正案**：`if "optional_skills" not in updated_manifest:` に変更し、キー自体が欠落している旧版マニフェストのみを補完対象とする。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`・2026-12-05 人間承認）
* **理由**：`manifest.py` の仕様（キー未記載のみ後方互換・明示的 `null` は `ERROR`）と `upgrade.py` の判定を厳密に一致させるため修正する。

## 修正内容

* **修正概要**：`installer/upgrade.py` の `_run_upgrade()` 冒頭（Step 1 の前）に既存マニフェスト `optional_skills` の型検証（`dict` かつ各値が `bool`）を追加し、さらに Step 4 の補完条件を `if "optional_skills" not in updated_manifest:` へ厳格化するとともに非 `dict` 時は `UpgradeError` を送出するよう修正した。これにより、旧版未記載キーのみを後方互換で補完し、明示的な `"optional_skills": null` 等のスキーマ違反は `--dry-run`・本番実行ともにファイル変更前にエラー検出する。  
* **変更ファイル**：`installer/upgrade.py`、`tests/test_lifecycle.py`  
* **検証結果**：Linux（Python 3.14.4）にて `tests/test_lifecycle.py::TestUpdateUpgradeAndMigrations::test_upgrade_rejects_explicit_null_optional_skills` を追加し、明示的 `"optional_skills": null` のリポジトリに対する `update.py --dry-run` および本番実行がともに終了コード `1` となり、マニフェストが書き換わらないことを確認した（全 46 テスト OK）。  
* **関連コミット**：作業ブランチ `feature/20261204-220008-ticket-optional-skills-and-write-markdown` 上の未コミット差分（比較基点 `655550f`）

## 独立再確認結果

* **判定**：解消（`done`・2026-12-05 独立コンテキストワーカー実物照合）  
* **確認根拠**：`installer/upgrade.py` の `_run_upgrade()` 冒頭（Step 1・Step 2 より前）での `optional_skills` 型検証（`dict`・各値 `bool`）および Step 4 の `if "optional_skills" not in updated_manifest:` 判定・非 `dict` 時 `UpgradeError` 送出が `manifest.py` 仕様と整合し、`--dry-run`・本番ともにファイル変更前に不正値を検出しつつ旧版未記載キーの後方互換補完を維持していること、および `tests/test_lifecycle.py` の回帰テストを確認した。  
* **実行環境**：独立ワーカー静的実物照合（`view_file`）＋親セッション Linux / Python 3.14.4（全 46 テスト OK・`doctor.py` OK=9/WARN=0/ERROR=0）  
* **未確認事項**：サブエージェント環境でのシェル直接実行不可（動的検証は親セッション結果に依拠）、Windows 実機検証未実施
