# 作業計画

## 合意した仕様

- **背景と横断調査結果**：`tests/` 全 5 ファイル（`helpers.py`・`test_daily_scripts.py`・`test_lib.py`・`test_lifecycle.py`・`test_user_guide.py`）を横断点検した結果、現在版 `aico_version` への不整合依存および負系偽陽性リスクは `tests/test_lifecycle.py` のアップグレード系テスト 4 件に限定されている。
- **修正対象（`tests/test_lifecycle.py` の 4 テストのみ）**：
  1. `test_optional_skills_install_upgrade_legacy_migration_and_dry_run`（行 1196–1292）：サブケース 1 は `INSTALLER_DIR / "install.py"` の実行を維持したまま `--source` のみを `str(src_base)`（`src_base = make_source_copy(base / "src_base", version="0.3.0", strip_git=True)`）へ変更し、更新先を `src_vnext = make_source_copy(base / "src_vnext", version="0.3.1", strip_git=True)` とする（1234・1249 行目のマーカーコメントも `<!-- v0.3.1 marker -->` へ揃える）。サブケース 3（`repo_legacy`）の `setup_installed_repo` にも `source_dir=src_base` を明示渡しして `REPO_ROOT`（および将来の `schema_version` 変更）依存を完全に排除したうえで `aico_version = "0.2.2"` を設定し、同じく `src_vnext`（`0.3.1`）へアップグレードする。
  2. `test_upgrade_rejects_explicit_null_optional_skills`（行 1293–1315）：`src_v1 = make_source_copy(base / "src_v1", version="0.1.0", strip_git=True)` を `setup_installed_repo(..., source_dir=src_v1)` へ渡し、`src_v2 = make_source_copy(base / "src_v2", version="0.2.0", strip_git=True)` へ更新する。あわせて `parse_json_output(p_upg)` の `errors` に `"optional_skills"` が含まれ `"ダウングレード"` が含まれないことを検証し、偽陽性を防止する。
  3. `test_upgrade_protects_custom_skills_base_compares_core_and_reinjects_overlay`（行 1316–1442）：`src_v0 = make_source_copy(base / "src_v0", version="0.2.0", strip_git=True)` を `setup_installed_repo(..., source_dir=src_v0)` へ渡し、後続の `0.3.0` → `0.3.1` → `0.3.2` がすべて前向きアップグレードとなるよう独立させる。さらに負系サブケース 4（`AICO:OVERRIDE` 破損）・サブケース 5（非 UTF-8 オプショナルスキル）で `parse_json_output` により期待エラー理由（`"AICO:OVERRIDE"`・`"UTF-8"`）を含み `"ダウングレード"` を含まないことを検証し、偽陽性を防止する。
  4. `test_upgrade_migrates_legacy_single_file_write_markdown_to_dir_layout`（行 1444–1584）：導入後に `aico_version = "0.3.0"` を手作業上書きしていた構成から、他のアップグレードテストと揃えて `src_v030 = make_source_copy(base / "src_v030", version="0.3.0", strip_git=True)` を `setup_installed_repo(..., source_dir=src_v030)` へ明示渡しして `REPO_ROOT` 依存を完全に排除する。
- **非対象・制約**：
  - プロダクトコード（`installer/upgrade.py` のダウングレード禁止仕様等）・`template/`・`docs/` は変更しない。
  - `test_distribution_source_versions_are_consistent_semver` 等の配布原本整合チェックや、`install.py` 単体テスト（`--source REPO_ROOT` のガード検証）は現在版に依存しないため変更しない。

## ステップ一覧

- [x] `tests/test_lifecycle.py` の対象 4 テストを `make_source_copy` 明示版ベースのアップグレード構成へ修正し、負系テスト 3 箇所（`optional_skills: null`・`AICO:OVERRIDE` 破損・非 UTF-8 スキル）へエラー理由アサートを追加する
- [x] Linux 環境で通常の自動テストスイート全件（`uv run -m unittest discover -s tests -v`）を実行し、全 81 テスト通過を確認する
- [x] 作業ツリーを汚さない一時コピー（`.gitattributes` 等のドットファイルを含む全体複製）へ `cd` したうえで `aico_version` / `AICO_VERSION` を仮想将来版（`9.9.9`）へ変更し、全 81 テストが通過することを実測検証する（検証後に一時コピーを削除する）
- [x] `tools/aico.sh doctor --strict --json` の `ERROR=0 / WARN=0` 確認、および独立実装レビュー（`aico-review`）を実施する

## 検証方針

- **対象環境（DoR 合意済み）**：Linux（`uv run -m unittest discover -s tests -v` および `tools/aico.sh doctor --strict --json`）。
- **仮想将来版回帰検証**：`/tmp` 配下へ `.gitattributes` 等のドットファイルを含めてリポジトリ全体を複製し（`cp -a` / `shutil.copytree` 等）、複製先のルートディレクトリへ `cd` した状態で（元作業ツリーの `tests.helpers` が誤インポートされる偽通過を防ぐため）`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py` を `"9.9.9"` へ書き換えて `uv run -m unittest discover -s tests -v` の全 81 テスト通過を確認する（検証完了後に一時コピーを削除する）。
- **未実施環境と根拠**：Windows 11 実機検証（管理者権限・`gsudo -i Medium`）は本チケットでは未実施とし、直後に再開する `v0.4.0` リリース Runbook（`20261216-003958-release-v0-4-0`）の手順 4 にて全面検証する（DoR 合意済み）。
- **独立レビュー観点**：テストの本来の検証意図が弱まっていないか・負系テストの偽陽性が残っていないか・`tests/` 内に他の現在版依存が残っていないかを独立ワーカー（`aico-review`）で確認する。

## 判断ログ

- **設計フェーズのスキップ**：変更対象は `tests/test_lifecycle.py` のみであり、システム設計書（`docs/03.spec/`）・マニュアルへの影響がないため、`design` フェーズをスキップして `implementation / working` へ直接進む構成を推奨する。
- **バージョン分離方式**：現在版を動的に読み取って加算する方式ではなく、同ファイル内の他アップグレードテスト（`0.1.0 → 0.2.0` 等）と同じく `make_source_copy(..., version=...)` で基準版と目標版を明示指定する方式を採用する（可読性・再現性・既存テストとの一貫性を優先）。
- **仮想将来版（`9.9.9`）検証の一時コピー実施**：作業ブランチへテスト用の版更新差分を混入させずに将来版耐性を実証するため、一時コピー上で検証を実行して終了後に削除する。
