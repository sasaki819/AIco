---
id: implementation-round1-004-doctor-warn-remediation-claude-md-misclassification
title: doctor.py の _sync_warn_remediation が custom/skills/CLAUDE.md の警告を誤分類する
status: done
created: 2026-12-06 01:16:41
updated: 2026-12-06 08:04:58
severity: minor
reviewer: Independent Implementation Reviewer (research)
---

# doctor.py の _sync_warn_remediation が custom/skills/CLAUDE.md の警告を誤分類する

## 対象

* 対象ファイル：`template/management/scripts/doctor.py:177-191`（`_sync_warn_remediation`）
* 比較基点：`edb91f6`

## 指摘内容と根拠

### 指摘内容

`_sync_warn_remediation` の条件分岐順により、`<management_root>/custom/skills/CLAUDE.md` に対する警告が `CLAUDE.md` 本体向けの改善案へ誤分類される。

### 根拠

* `_sync_error_remediation`（169 行目）では `custom/skills` を `CLAUDE.md` より先に判定しているが、`_sync_warn_remediation`（178 行目）では `if "CLAUDE.md" in warning:` を最優先で判定している。
* そのため、誤って `management/custom/skills/CLAUDE.md` を配置した際の警告（非 `aico-*` スキル向け警告や空ファイル警告等）に対し、本来の `custom/skills/` 整理案内ではなく `"CLAUDE.md の内容を確認してください"` が出力される。

### 推奨修正案

* `CLAUDE.md` 保護警告の判定を `warning.startswith("CLAUDE.md ")` に限定するか、`custom/skills/` 系警告の判定を先に評価するよう分岐順を修正する。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-06 人間承認）
* **理由**：`custom/skills/CLAUDE.md` 配置時の警告に対する改善案内が `CLAUDE.md` 本体向けへ誤分類される不整合を解消するため。

## 修正内容

* **修正概要**：
  * `template/management/scripts/doctor.py` の `_sync_warn_remediation`（および `_sync_error_remediation`）の `CLAUDE.md` 判定を `warning.startswith("CLAUDE.md ")` / `error.startswith("CLAUDE.md ")` へ厳密化し、`custom/skills/CLAUDE.md` に対する警告が `custom/skills/` 整理案内へ正しく分類されるよう修正した。
  * `tests/test_daily_scripts.py`（`test_skill_overlay_review_regressions`）に `custom/skills/CLAUDE.md` 警告の改善案内検証テストを追加した。
* **関連コミット**：作業ツリー未コミット差分（比較基点 `edb91f6`）
* **検証結果**：Linux / Python 3.14.4 で `python3 -m unittest discover -s tests -v` 全 52 件 OK

## 独立再確認結果

* **判定**：解消（`done`、2026-12-06 独立再確認）
* **確認根拠**：`doctor.py` の `_sync_error_remediation`（L169）および `_sync_warn_remediation`（L175）が `startswith("CLAUDE.md ")` へ厳密化され、`custom/skills/CLAUDE.md` の警告が `custom/skills/` 整理案内へ正しく分類されることを確認。`tests/test_daily_scripts.py` の回帰テストも照合済み。
* **実行環境**：独立ワーカー（`research`）による実物静的精読＋親セッション（Linux / Python 3.14.4）での `unittest` 52/52 OK・`doctor.py` OK
* **未確認事項**：ワーカー環境でのコマンド直接実行（サンドボックス制約）、Windows 実機検証
