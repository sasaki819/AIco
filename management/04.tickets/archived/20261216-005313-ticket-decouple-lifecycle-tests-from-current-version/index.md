---
id: 20261216-005313-ticket-decouple-lifecycle-tests-from-current-version
title: test_lifecycle.py のアップグレードテストを現在版 aico_version から独立させる
status: done
created: 2026-12-16 00:53:13
updated: 2026-12-16 17:54:05
phase: closing
phase_status: done
branch: feature/20261216-005313-ticket-decouple-lifecycle-tests-from-current-version
parent: null
children: []
discussions: []
adrs: []
---

# test_lifecycle.py のアップグレードテストを現在版 aico_version から独立させる

## 概要

`v0.4.0` リリース Runbook（`20261216-003958-release-v0-4-0`）の手順 3.1 事前テストにて、`template/management/aico-manifest.json` の `aico_version` を `"0.4.0"` へ更新した際に `tests/test_lifecycle.py` のアップグレードテスト 2 件がダウングレード禁止エラー（`現在: v0.4.0, 目標: v0.3.0`）で失敗し、さらに 1 件の負系テストで偽陽性リスクが判明した。`REPO_ROOT`（現在版 `aico_version`）に依存せず明示的な基準版からのアップグレードを検証するようテストを改修し、今後のバージョンアップ（`0.4.0`・`0.5.0`・`1.0.0` 等）でもテストが壊れないようにする。

- **対象**：
  - `tests/test_lifecycle.py` の `test_optional_skills_install_upgrade_legacy_migration_and_dry_run`（行 1196–1292）
  - `tests/test_lifecycle.py` の `test_upgrade_rejects_explicit_null_optional_skills`（行 1293–1315）
  - `tests/test_lifecycle.py` の `test_upgrade_protects_custom_skills_base_compares_core_and_reinjects_overlay`（行 1316–1442）
  - `tests/test_lifecycle.py` の `test_upgrade_migrates_legacy_single_file_write_markdown_to_dir_layout`（行 1444–1584）
  - `tests/` 全体の同種バージョン依存ハードコード横断点検（`tests/helpers.py` 含む）
- **非対象**：
  - プロダクトコード（`installer/upgrade.py` のダウングレード禁止仕様など）の仕様変更
  - 本体の `aico_version` 更新（`v0.4.0` リリース Runbook 側で実施する）

## AC（受け入れ条件）

- [x] 対象 4 テストが `REPO_ROOT` の現在版 `aico_version` に依存せず、明示的な基準版ソースからのアップグレードで検証されること
- [x] 負系テスト 3 箇所（`test_upgrade_rejects_explicit_null_optional_skills` の `optional_skills: null`、および `test_upgrade_protects_custom_skills_base_compares_core_and_reinjects_overlay` の `AICO:OVERRIDE` 破損・非 UTF-8 スキル）がダウングレード拒否ではなく期待するエラー理由で終了コード `1` となることを検証していること
- [x] `tests/` 全体を横断点検し、現在版 `aico_version` を将来版（例：`0.4.0` や `9.9.9`）へ変更しても同様に失敗・偽陽性となる箇所がないこと
- [x] Linux 環境で `uv run -m unittest discover -s tests -v` が全件通過し、`tools/aico.sh doctor --strict` が `ERROR=0 / WARN=0` であること（Windows 11 実機検証は直後に再開する `v0.4.0` リリース手順 4 にて全面実施する方針で DoR 合意済み）

## DoR（着手合意）

- **任せる範囲**：`tests/` の横断調査・計画・修正・自動テスト・独立レビュー準備までを AI 主導で実施する
- **未決事項**：なし（修正対象は `tests/` のみに限定し、`installer/upgrade.py` のダウングレード禁止仕様は変更しない。検証環境は本チケットでは Linux［全テスト通過＋仮想将来版回帰確認＋`doctor --strict`］とし、Windows 11 実機検証は直後に再開する `v0.4.0` リリース手順 4 にて全面実施する）
- **着手合意**：合意済み（2026-12-16）

## 現在地

- **状況**：完了確定（`done / closing / done`）
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：`main` へマージして一覧を再生成し、`v0.4.0` リリース Runbook（`20261216-003958-release-v0-4-0`）を再開する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `tests/test_lifecycle.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：AC 4/4 すべて達成（[plan.md](plan.md) 4/4 `- [x]`）。`tests/test_lifecycle.py` の対象 4 テストを明示基準版ソースからのアップグレードへ独立させ、負系 3 箇所へ期待エラー文言・非ダウングレードアサートを追加。Linux（Python 3.14.4 / `uv` 0.13.8・`uv run` Python 3.13.18 / Git 2.53.0）にて通常 `unittest` 81/81 OK（50.705s）、一時コピー `9.9.9` 81/81 OK（51.123s）、`doctor --strict` `OK=9 / WARN=0 / ERROR=0`。計画レビュー指摘 3 件すべて `done`・独立実装レビュー指摘 0 件（独自実測でも `uv` 81/81 OK・`python3` 81/81 OK・`9.9.9` 81/81 OK・`0.4.0` `test_lifecycle` 22/22 OK、[review/index.md](review/index.md)）。
- **未検証項目と人の判断結果**：Windows 11 実機検証（管理者権限・`gsudo -i Medium`）は本チケットでは未実施とし、直後に再開する [AIco v0.4.0 リリース実施（20261216-003958-release-v0-4-0）](../../../05.runbooks/release-version/records/20261216-003958-release-v0-4-0/index.md) の手順 4 にて全面実施する方針（2026-12-16 人間承認済み）
- **プロジェクト側設計書・仕様書の更新確認**：更新不要（変更対象は `tests/test_lifecycle.py` のみであり、`docs/03.spec/`・マニュアル等の仕様変更を伴わないため）
- **ADR の要否判断**：不要（既存の標準テストパターン `make_source_copy` + `source_dir` 明示渡しへの統一であり、新規アーキテクチャ決定ではないため）
- **関連記録への導線確認**：引き継ぎ元 Runbook 実施記録（[20261216-003958-release-v0-4-0](../../../05.runbooks/release-version/records/20261216-003958-release-v0-4-0/index.md)）との相互参照・相対リンクおよびレビュー記録（[review/index.md](review/index.md)）を確認済み

## 親子チケット・関連

- 引き継ぎ元 Runbook 実施記録：[AIco v0.4.0 リリース実施（20261216-003958-release-v0-4-0）](../../../05.runbooks/release-version/records/20261216-003958-release-v0-4-0/index.md)
