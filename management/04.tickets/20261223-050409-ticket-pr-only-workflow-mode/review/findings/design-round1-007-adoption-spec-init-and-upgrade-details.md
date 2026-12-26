---
id: design-round1-007-adoption-spec-init-and-upgrade-details
title: 08.adoption-and-migration.md の init.py 非対話判定・既存 JSON キー・挿入位置の補足不足
status: done
created: 2026-12-25 09:37:36
updated: 2026-12-25 21:07:57
severity: minor
reviewer: worker-high
---

# 08.adoption-and-migration.md の init.py 非対話判定・既存 JSON キー・挿入位置の補足不足

## 対象

- `docs/03.spec/08.adoption-and-migration.md`（L125、L141-L142、L153、L161、L264）
- 対比：`template/management/scripts/init.py`（L216-L226、L350-L430）、`installer/upgrade.py`（L1320-L1340）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **`init.py` の非対話モード判定（`has_setting_args`）への `--integration-policy` 記載漏れ**：`docs/03.spec/08.adoption-and-migration.md` L142（`--sync-refs` 行）は「単独指定時も非対話モードとして扱い TTY 対話ウィザードへ誤遷移しない」と明記しているが、L141（`--integration-policy` 行）および L153（Step 1）には `args.integration_policy is not None` および `bool(args.sync_refs)` の双方を `has_setting_args` 相当の判定へ含める旨が書かれていない。
- **`init.py` JSON 出力契約の既存キー維持の明記不足**：L161 は追加キー `"integration_policy"` および `"synced_ref_files"` のみを記述しており、現行 `init.py` が返却している既存 `data` キー（`dry_run`, `integration_branch`, `tools`, `optional_skills`, `source_repository`, `pr_template`, `pr_template_action`, `doctor`）を維持したまま追加する旨を明記すると実装時の契約ブレを防げる。
- **欠損 `"integration_policy"` 補完時のキー挿入位置およびフォールバック未記載**：L264（`upgrade.py` Step 4）のみ「`integration_branch` の直後へ `"integration_policy": "local-update"` を JSON キー順を維持して後方互換補完」と規定しており、L125（`install.py`）および L153（`init.py`）で欠損補完する際の挿入位置が揃って記載されていない。また `upgrade.py` Step 4 で万一 `integration_branch` キーが欠損している場合のフォールバック（末尾追加等）も未記載である。
- **改善案**：L141・L153 へ `--integration-policy` 単独指定時も非対話扱いとする旨、L161 へ既存 `data` キー維持の旨、および L125・L153・L264 へキー挿入位置（`integration_branch` 直後、未存在時は末尾追加等）をそれぞれ 1 行追記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-25）
- **理由**：`init.py` の非対話判定と既存 JSON `data` キー維持、および `install` / `init` / `upgrade` 間のキー挿入位置規約を揃えるため修正する。

## 修正内容

- **修正概要**：`docs/03.spec/08.adoption-and-migration.md` の 2.1 節・2.2 節・5.2 節 Step 4 へ、`init.py` の `--integration-policy` 単独指定時も非対話（`has_setting_args` 相当）で TTY 対話ウィザードへ誤遷移しない旨、JSON 出力 `data` で現行既存 8 キーを維持したまま `"integration_policy"`・`"synced_ref_files"` を追加する旨、および `install.py`・`init.py`・`upgrade.py` の `integration_policy` 欠損補完挿入位置（`integration_branch` 直後、`integration_branch` 未存在時は末尾）を明記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-pr-only-workflow-mode` 上、比較基点 `4729985` からの差分）

## 独立再確認結果

- **判定**：解消（`done`）
- **照合内容**：`docs/03.spec/08.adoption-and-migration.md` 2.2 節（オプション表および Step 1）に `--integration-policy` 単独指定時の非対話判定（`has_setting_args` 相当）が明記され、JSON 出力契約に現行 `template/management/scripts/init.py` の既存 8 キー（`dry_run`・`integration_branch`・`tools`・`optional_skills`・`source_repository`・`pr_template`・`pr_template_action`・`doctor`）維持が追記され、さらに 2.1 節（`install.py`）・2.2 節（`init.py`）・5.2 節 Step 4（`upgrade.py`）のすべてで `integration_policy` 欠損補完時の挿入位置（`integration_branch` 直後、未存在時は末尾）が統一されたことを確認した。
- **実行環境**：Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8
- **未確認事項**：設計レビュー再確認のため実装変更・自動テスト実行・Windows 11 検証は未実施。対象外周辺文書および Part 2 範囲の本文更新は未照合。
