---
id: 20261216-005313-ticket-decouple-lifecycle-tests-from-current-version
title: test_lifecycle.py のアップグレードテストを現在版 aico_version から独立させる
status: open
created: 2026-12-16 00:53:13
updated: 2026-12-16 00:53:13
phase: drafting
phase_status: working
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
  - `tests/test_lifecycle.py` の `test_optional_skills_install_upgrade_legacy_migration_and_dry_run`（行 1200–1240）
  - `tests/test_lifecycle.py` の `test_upgrade_rejects_explicit_null_optional_skills`（行 1293–1315）
  - `tests/test_lifecycle.py` の `test_upgrade_protects_custom_skills_base_compares_core_and_reinjects_overlay`（行 1316–1442）
  - `tests/` 全体の同種バージョン依存ハードコード横断点検（`tests/helpers.py` 含む）
- **非対象**：
  - プロダクトコード（`installer/upgrade.py` のダウングレード禁止仕様など）の仕様変更
  - 本体の `aico_version` 更新（`v0.4.0` リリース Runbook 側で実施する）

## AC（受け入れ条件）

- [ ] 対象 3 テストが `REPO_ROOT` の現在版 `aico_version` に依存せず、明示的な基準版ソースからのアップグレードで検証されること
- [ ] `test_upgrade_rejects_explicit_null_optional_skills` がダウングレード拒否ではなく `optional_skills` 不正（`null`）を理由にエラー終了（終了コード `1`）することを検証していること
- [ ] `tests/` 全体を横断点検し、現在版 `aico_version` を将来版（例：`0.4.0` や `9.9.9`）へ変更しても同様に失敗・偽陽性となる箇所がないこと
- [ ] Linux 環境で `uv run -m unittest discover -s tests -v` が全件通過し、`tools/aico.sh doctor --strict` が `ERROR=0 / WARN=0` であること（Windows 11 実機検証の実施要否は DoR にて合意）

## DoR（着手合意）

- **任せる範囲**：`tests/` の調査・計画・修正・自動テスト・独立レビュー準備までを AI 主導で実施する
- **未決事項**：修正対象を `tests/` のみとしてよいか、本チケットでも Windows 11 実機テストを実施するか（直後の `v0.4.0` リリース手順 4 で全面検証するため Linux のみでよいか）
- **着手合意**：未合意

## 現在地

- **状況**：起票完了
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：DoR を確認し `aico-ticket-start` で作業ブランチを作成する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

変更されたプロジェクト資産はない。

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：
- **未検証項目と人の判断結果**：なし
- **プロジェクト側設計書・仕様書の更新確認**：未確認（不要時は理由を記載する）
- **ADR の要否判断**：未確認（不要時は理由、作成時は相対リンクを記載する）
- **関連記録への導線確認**：未確認

## 親子チケット・関連

- 引き継ぎ元 Runbook 実施記録：[AIco v0.4.0 リリース実施（20261216-003958-release-v0-4-0）](../../05.runbooks/release-version/records/20261216-003958-release-v0-4-0/index.md)
