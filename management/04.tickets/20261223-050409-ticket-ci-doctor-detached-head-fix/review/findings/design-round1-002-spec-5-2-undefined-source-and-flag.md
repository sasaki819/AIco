---
id: design-round1-002-spec-5-2-undefined-source-and-flag
title: docs/03.spec/07.scripts.md 5.2 で内部属性 source と is_ambiguous_detached が未定義のまま参照されている
status: done
created: 2026-12-24 03:05:02
updated: 2026-12-24 12:58:45
severity: minor
reviewer: worker-high
---

# docs/03.spec/07.scripts.md 5.2 で内部属性 source と is_ambiguous_detached が未定義のまま参照されている

## 対象

- `docs/03.spec/07.scripts.md` 314・322・323・331・358 行目（第 5.2 節・第 5.3 節）
- 比較基点：`main`（`3f3ee48`）
- 照合先：[plan.md](../../plan.md) 19〜36 行目・59〜94 行目

## 指摘内容と根拠

`docs/03.spec/07.scripts.md` は 314・322・323 行目で `source="invalid_manifest_fallback"` / `source="cli"` を、314・322・323・331 行目で `is_ambiguous_detached` を記載しているが、いずれも第 5.2 節内で定義・位置づけが説明されていない。

- **`source` の意味と出力先**：`data` の JSON 出力仕様（304 行目）に含まれない内部判定結果（`DoctorModeResolution`）の属性である旨が書かれておらず、優先 2〜4 の表（331〜346 行目）には `source` 列も存在しない。
- **`is_ambiguous_detached` と修復案内条件の対応**：358 行目（5.3）の修復案内条件は「優先 4 の未確定 detached HEAD 時」と記述しており、`is_ambiguous_detached == True` との対応が明示されていない。
- **改善提案**：5.2 冒頭に `mode`・`target_branch`・`source`・`is_ambiguous_detached` が JSON 出力外（`data.mode` のみ出力）の内部判定結果である旨を 1〜2 文で明記し、5.3 の `remediation` 分岐と `is_ambiguous_detached` を対応付けること（不要なら 5.2 から `source` リテラルを整理する選択も可）。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：第 5.2 節で参照する `source`・`is_ambiguous_detached` が JSON 出力外の内部属性である旨を冒頭に明記し、第 5.3 節の修復案内分岐と `is_ambiguous_detached` を明確に対応付ける。

## 修正内容

- **修正概要**：`docs/03.spec/07.scripts.md` 第 5.2 節冒頭に、内部判定結果（`DoctorModeResolution`）の 4 属性のうち `--json` へ出力するのは `data.mode` のみであり、`target_branch`・`source`・`is_ambiguous_detached` は JSON 出力外の内部属性である旨を追記し、第 5.3 節の修復案内列へ `is_ambiguous_detached == False` / `True` の対応を明記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：`docs/03.spec/07.scripts.md` 309 行目（第 5.2 節冒頭）で `DoctorModeResolution` の 4 属性（`mode`・`target_branch`・`source`・`is_ambiguous_detached`）のうち `--json` の `data` へ出力するのは `data.mode` のみであり、`target_branch`・`source`・`is_ambiguous_detached` は第 5.3 節の検査範囲および修復案内分岐に用いる JSON 出力外の内部属性である旨が明記され、358 行目（第 5.3 節 推奨修復手段列）で `is_ambiguous_detached == False` / `True` との対応が明示されたことを確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0（`tests/test_user_guide.py` 11 件通過）
- **未確認事項**：設計再確認のため実装（`doctor.py` / `_lib/indexes.py` / `_lib/git_utils.py`）・結合テスト・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
