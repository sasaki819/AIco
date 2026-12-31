---
id: implementation-round1-004-new-boundary-test-coverage-and-naming-gaps
title: 新規境界条件の回帰テスト網羅漏れと変数名不一致がある
status: done
created: 2026-12-31 01:02:03
updated: 2026-12-31 02:03:20
severity: minor
reviewer: worker-high
---

# 新規境界条件の回帰テスト網羅漏れと変数名不一致がある

## 対象

- `tests/test_daily_scripts.py`（L3201-3420）
- `tests/test_lifecycle.py`（L2765-2984, 特に L2947-2949）
- 比較基点：`4f9e40a`（作業ツリー上の未コミット差分を対象）

## 指摘内容と根拠

追加・更新されたテストに、以下のカバレッジ漏れと命名不一致がある。

- **`tests/test_daily_scripts.py` の未テスト境界**：
  - `doctor.py` Cat 3 における `.agents/skills/aico-*/scripts` シンボリックリンクおよび禁止拡張子シンボリックリンクの `ERROR` 検知が未テストである。
  - `management/` 内任意領域（`artifacts/` 等）を指す管理対象論理パス（主記録・`review/findings/`）のシンボリックリンクが未テストである（`implementation-round1-001` の見逃し原因）。
  - 同期先ルート（`.claude/skills`・`.github/skills`）非ディレクトリ異常時の `doctor.py` 経由エラーおよび修復案内が未テストである（`implementation-round1-002` の見逃し原因）。
- **`tests/test_lifecycle.py` の命名不一致と未テスト分岐**：
  - L2947-2949 の変数名 `p_s4_dry_json` が `--dry-run` なし実行の結果を保持しており、読み手に誤解を与える。
  - `upgrade.py` の `rebuild_indexes.py` 失敗時の `UpgradeError.warnings` 保持、`cur_t < (0, 5, 1) < tgt_t`（例：`0.4.0 -> 0.6.0`）、および `--pretty` 出力時の移行案内警告が未テストである。

推奨修正：

- `p_s4_dry_json` を `p_s4_json` 等へ改名し、上記未テスト境界の回帰テストを追加すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-31 人間承認）
- **理由**：新規境界条件の回帰テスト網羅を補強し、誤解を招く変数名を整理するため。

## 修正内容

- `tests/test_lifecycle.py` の変数名 `p_s4_dry_json` を実態に合わせて `p_s4_json` へ改名した。
- `tests/test_daily_scripts.py` に、`doctor.py` Category 3 の `.agents/skills/aico-*/scripts` および禁止拡張子シンボリックリンク検知テスト、任意領域（`artifacts/`）およびリポジトリ外を指す管理対象論理パス（主記録・`review/findings/`）シンボリックリンク境界テスト、ならびに同期先ルート非ディレクトリ異常時の修復案内テストを追加した。
- `tests/test_lifecycle.py` に、`upgrade.py` の `rebuild_indexes.py` 失敗時における `UpgradeError.warnings` 保持、`0.4.0 -> 0.6.0`（`cur_t < (0, 5, 1) < tgt_t`）経路、および `--pretty` 出力時の移行案内警告の回帰テストを追加した。
- 関連コミット：未コミット（作業ツリー上の修正、`implementation-round1-004` 対応）

## 独立再確認結果

- **判定**：解消（`status: done`、2026-12-31 再確認）
- **確認内容**：
  - `tests/test_lifecycle.py` の `p_s4_dry_json` が `p_s4_json`（L2947）へ改名され、旧変数名の残存がないことを確認した。
  - `tests/test_daily_scripts.py` に Cat 3 シンボリックリンク境界・任意領域およびリポジトリ外を指す管理対象シンボリックリンク境界・同期先ルート非ディレクトリ異常と修復案内の各テストが追加され、すべて通過することを確認した。
  - `tests/test_lifecycle.py` に `rebuild_indexes.py` 失敗時の `UpgradeError.warnings` 保持、`0.4.0 -> 0.6.0`（`cur_t < (0, 5, 1) < tgt_t`）、および `--pretty` 出力時の移行案内警告の回帰テストが追加され、すべて通過することを確認した。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・実物照合＋最小再現＋関連単体テスト 79 件通過）
- **未確認事項**：全自動テストスイート・Windows 11（管理者／通常権限）実機テスト・Windows ジャンクション（`Path.is_junction`）挙動・`tools/aico doctor --strict`・各 AI ツール実機動作確認は未実施（修正差分は未コミット・`4f9e40a` 基点）
