---
id: planning-round1-008-pr-mode-text-output-and-remediation
title: prモードのテキスト出力とreview/index.mdドリフト時の修復案内が未規定
status: done
created: 2026-12-23 20:32:49
updated: 2026-12-24 01:44:12
severity: minor
reviewer: worker-high
---

# prモードのテキスト出力とreview/index.mdドリフト時の修復案内が未規定

## 対象

- [plan.md](../../plan.md) 12 行目・41〜42 行目
- 比較基点：`main`（`3f3ee48`）
- 照合先：`template/management/scripts/doctor.py` 1043〜1049 行目・1065〜1075 行目、`template/management/scripts/rebuild_indexes.py` 45〜46 行目、`tests/test_daily_scripts.py` 2177〜2191 行目

## 指摘内容と根拠

`plan.md` は JSON 出力の `data.mode` 追加および優先 4 `WARN` 時の `--mode pr` ヒント追記を定義しているが、以下の 2 点が未規定である。

- **人間向けテキスト出力（`--json` / `--pretty` なし）**：判定モード（`integration` / `pr`）および `target_branch is None` による「一覧鮮度検査スキップ」をテキスト出力（サマリ行や Category 7 `OK` 文言）へ表示するかどうかが未記載である。表示しない場合、利用者が「検査して OK だった」のか「対象ブランチ未特定のためスキップした」のか判別できない。なお、既存テスト（`tests/test_daily_scripts.py` 2177〜2191 行目）は `[OK]`・`[WARN]`・カテゴリ名のみを検証している。
- **`pr` モードでの `review/index.md` 鮮度ドリフト時の `remediation`**：現行 `doctor.py` 1048 行目は一律で `tools/aico rebuild_indexes を実行してください` を案内するが、非統合ブランチ上で全体再生成を実行すると `rebuild_indexes.py` 45〜46 行目のブランチガードにより終了コード `1` で拒否される。本チケットで `tools/aico rebuild_indexes --scope reviews --target <チケットID>` へ分岐するか、既存案内維持（スコープ外）とするかが未規定である。

- **改善提案**：テキスト出力でのモード／スキップ表示方針と、`pr` モード時の `review/index.md` 修復案内方針（対応またはスコープ外明記）を追記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：人間向けテキスト出力でのモード・スキップ事実の明示方針と、`pr` モードで `review/index.md` 鮮度ドリフトを検出した際の修復案内（`rebuild_indexes --scope reviews --target <チケットID>` への分岐）を `plan.md` へ規定する。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の「合意した仕様 1」「合意した仕様 4」「検証方針」を更新し、人間向けテキスト出力での判定モード表示および `target_branch is None` スキップ明示方針、ならびに `pr` モードの `review/index.md` 鮮度ドリフト時に `tools/aico rebuild_indexes --scope reviews --target <チケットID>` を案内する分岐を規定した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：[plan.md](../../plan.md) 13 行目・97〜99 行目・137 行目・139 行目で、人間向けテキスト出力の判定モード表示・`target_branch is None` スキップ明示方針、および `pr` モードの `review/index.md` 鮮度ドリフト時の `tools/aico rebuild_indexes --scope reviews --target <チケットID>` 分岐（`template/management/scripts/rebuild_indexes.py` 45 行目のガード条件および `indexes.py` の `to_posix_rel()` 出力形式と整合）が規定されたことを確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：計画再確認のため実装・自動テスト実行・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
