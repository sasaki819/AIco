---
id: implementation-round1-001-installer-optional-skills-fail-closed-tests
title: installer/install.py・upgrade.py の退避原本異常時 fail-closed テストが tests/test_lifecycle.py に欠落している
status: done
created: 2026-12-13 22:18:23
updated: 2026-12-14 00:53:18
severity: major
reviewer: worker-high
---

# installer/install.py・upgrade.py の退避原本異常時 fail-closed テストが tests/test_lifecycle.py に欠落している

## 対象

* 比較基点：`8483131`（`main`）〜作業ツリー
* `tests/test_lifecycle.py`（L846-942・L1094-1234）
* `installer/install.py`（L112-262・L510）・`installer/upgrade.py`（L138-289・L1012-1030）
* `docs/03.spec/08.adoption-and-migration.md`（L230・L259・L261）・`plan.md`（L82）

## 指摘内容と根拠

* `docs/03.spec/08.adoption-and-migration.md` 5.4 節（L259）は、`installer/install.py` の必須検証ケースとして「ディレクトリ型オプショナルスキル（`references/` 等含む）の再帰展開と退避原本競合・欠損時の `InstallError` 停止」を明記している。
* また同章 L230 および `plan.md` L82 では、stdlib-only 制約により `_lib/` を import できない `installer/` 側の独立解決ヘルパーについて、テストで仕様一致を担保する方針としている。
* しかし `tests/test_lifecycle.py` の該当テストは正常系および旧 `.md` からの正常移行のみであり、`_resolve_optional_skill_sources`・`_validate_and_collect_optional_skills` の fail-closed 分岐（`.md` とディレクトリの両存競合、`SKILL.md` 欠損、`scripts/` 混入・禁止拡張子、BOM / 非 UTF-8、リポジトリ外・破損シンボリックリンク時に終了コード `1` かつ既存ファイル無変更で停止すること）を検証するテストが欠落している。
* **推奨修正案**：`tests/test_lifecycle.py` に、`install.py`（配布元異常）および `upgrade.py`（配布元・導入先双方の異常）での fail-closed（終了コード `1`＋`snapshot_tree` 不変）を検証するテストを追加すること。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-14）
* **理由**：`installer/` は stdlib-only の独立実装であり、`docs/03.spec/08.adoption-and-migration.md` および `plan.md` の方針どおり fail-closed 分岐を自動テストで担保する必要があるため。

## 修正内容

* `tests/test_lifecycle.py` へ以下 5 テストメソッドを追加し、`installer/install.py`・`installer/upgrade.py` の退避原本異常時 fail-closed（終了コード `1`＋`snapshot_tree` 不変）およびリポジトリ内有効ディレクトリシンボリックリンクの一貫動作を検証できるようにした（関連コミット：未コミット作業ツリー）。
  * `TestInstallAndInit.test_install_optional_skills_fail_closed_on_invalid_sources`
  * `TestInstallAndInit.test_install_optional_skills_symlink_guards_with_skip`
  * `TestInstallAndInit.test_install_optional_skills_valid_internal_dir_symlink_consistency`
  * `TestUpdateUpgradeAndMigrations.test_upgrade_optional_skills_fail_closed_on_invalid_sources`
  * `TestUpdateUpgradeAndMigrations.test_upgrade_optional_skills_symlink_guards_and_internal_consistency_with_skip`
* 検証結果：Linux（Python 3.14.4）65/65 OK、Windows 11 VM（管理者権限 / Python 3.15.2 / `uv` 0.13.10）65/65 OK、Windows 11 VM（通常ユーザー `gsudo -i Medium`）OK（シンボリックリンク権限 `WinError 1314` のみ仕様通りスキップ）。

## 独立再確認結果

* **判定**：解消（`done`、独立ワーカー `worker-high` による実物照合・2026-12-14）
* **確認根拠**：`tests/test_lifecycle.py` に追加された 5 テストメソッド（`install.py`・`upgrade.py` の配布元/導入先異常 fail-closed 終了コード `1`＋`snapshot_tree` 不変、および `create_symlink_or_skip` を専用メソッドへ分離した Windows `WinError 1314` 対応）を実物照合し、Linux（Python 3.14.4）で全 65 件通過を確認。新規指摘なし。
* **実行環境・未確認事項**：独立ワーカーは Linux / Python 3.14.4（65/65 OK）。ワーカーからは Windows 実機および実ネットワーク HTTPS 取得は未確認（親セッションにて Windows 11 VM 管理者 65/65 OK・一般 `gsudo -i Medium` OK を実測済み）。
