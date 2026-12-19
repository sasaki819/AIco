---
id: planning-round1-001-explicit-source-for-legacy-opt-subcase
title: test_optional_skills_install_upgrade_legacy_migration_and_dry_run のサブケース 3 における source_dir=REPO_ROOT 依存解消漏れとマーカー整合
status: done
created: 2026-12-16 09:49:08
updated: 2026-12-16 12:54:33
severity: minor
reviewer: Independent Plan Reviewer (worker-high)
---

# test_optional_skills_install_upgrade_legacy_migration_and_dry_run のサブケース 3 における source_dir=REPO_ROOT 依存解消漏れとマーカー整合

## 対象

- `management/04.tickets/20261216-005313-ticket-decouple-lifecycle-tests-from-current-version/plan.md`（7 行目）
- 照合先：`tests/test_lifecycle.py`（1196–1292 行目、特に 1202–1205・1234・1249・1254–1264 行目）、`tests/helpers.py`（78 行目）、`installer/upgrade.py`（969–973 行目）
- 比較基点：`main`（`047fdc6`）

## 指摘内容と根拠

- **問題点**：`plan.md` 7 行目は `test_optional_skills_install_upgrade_legacy_migration_and_dry_run` のサブケース 1（初期導入の `src_base` 化）とサブケース 2・3 の更新先（`src_vnext` = `0.3.1`）を規定しているが、サブケース 3（`tests/test_lifecycle.py` 1254–1264 行目の `repo_legacy`）における `setup_installed_repo(..., source_dir=...)` の明示指定漏れが残っている。また、サブケース 1 の `install.py` 実行パス維持方針と `<!-- v0.3.0 marker -->` の版表記整合が明記されていない。
- **実物に基づく根拠**：
  - `tests/test_lifecycle.py` 1254–1259 行目は `setup_installed_repo` の `source_dir` を省略しており、`tests/helpers.py` 78 行目の既定値 `source_dir: Path = REPO_ROOT` が参照されたうえで直後に `aico_version = "0.2.2"` のみを上書きしている。将来 `template/management/aico-manifest.json` の `schema_version` が `2` 以上へ上がった際、`repo_legacy`（`schema_version: 2`）から `src_vnext`（`make_source_copy` 既定 `schema_version=1`）への更新が `installer/upgrade.py` の `_resolve_migration_chain` で失敗する潜在リスクがある。
  - サブケース 1（1202–1205 行目）は `INSTALLER_DIR / "install.py"` の実行を維持し `--source` のみ `str(src_base)` へ切り替えることを明記し、1234・1249 行目の `<!-- v0.3.0 marker -->` も更新先 `0.3.1` に合わせて `<!-- v0.3.1 marker -->` とするのが明確である。
- **修正案**：`plan.md` 7 行目へ以下 3 点を追記する。
  1. サブケース 1 は `INSTALLER_DIR / "install.py"` 実行を維持し `--source` のみを `str(src_base)` へ変更する。
  2. サブケース 3 の `setup_installed_repo` にも `source_dir=src_base`（または `version="0.2.2"`）を明示渡しし、`REPO_ROOT` 依存を完全に排除する。
  3. 1234・1249 行目のマーカーコメントを `<!-- v0.3.1 marker -->` へ揃える。

## 採否判断（人間選別）

- 採用（`in-progress`）：2026-12-16 人間判断により採用。サブケース 3 の `REPO_ROOT` 依存も完全排除し、サブケース 1 の `install.py` パス維持方針とマーカー表記整合を `plan.md` へ明記する。

## 修正内容

- `plan.md` の対象 1（`test_optional_skills_install_upgrade_legacy_migration_and_dry_run`）を更新し、サブケース 1 の `INSTALLER_DIR / "install.py"` 実行維持と `--source str(src_base)` 化、サブケース 3（`repo_legacy`）の `setup_installed_repo(..., source_dir=src_base)` 明示指定、および 1234・1249 行目の `<!-- v0.3.1 marker -->` 統一を追記した（作業ブランチ上の未コミット変更として反映済み）。

## 独立再確認結果

- **判定**：解消（2026-12-16、`Independent Plan Recheck Reviewer (worker-high)` による実物照合）
- **照合根拠**：`plan.md` 7 行目に、サブケース 1 の `INSTALLER_DIR / "install.py"` 維持＆`--source str(src_base)` 化、`<!-- v0.3.1 marker -->` 統一、およびサブケース 3（`repo_legacy`）の `setup_installed_repo(..., source_dir=src_base)` 明示指定が漏れなく追記されていることを確認。
- **実行環境**：Linux `7.0.0-48-generic` / `Python 3.14.4` / `uv 0.13.8`（`uv run` 実行系 `Python 3.13.18`） / `git 2.53.0` / `doctor --strict`（`OK=9 / WARN=0 / ERROR=0`）
- **未確認事項**：改修コードへの実適用と `unittest` / 仮想将来版 `9.9.9` 実行（実装フェーズで実施予定）、Windows 11 実機検証（`v0.4.0` リリース手順 4 へ委譲）
