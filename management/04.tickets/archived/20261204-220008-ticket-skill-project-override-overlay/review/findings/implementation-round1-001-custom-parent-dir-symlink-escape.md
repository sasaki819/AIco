---
id: implementation-round1-001-custom-parent-dir-symlink-escape
title: custom 親ディレクトリ経由のシンボリックリンク脱出が境界ガードをすり抜ける
status: done
created: 2026-12-06 01:16:41
updated: 2026-12-06 08:04:58
severity: major
reviewer: Independent Implementation Reviewer (research)
---

# custom 親ディレクトリ経由のシンボリックリンク脱出が境界ガードをすり抜ける

## 対象

* 対象ファイル：`template/management/scripts/_lib/agents_sync.py:204-239`（`_load_skill_overlays`）
* 比較基点：`edb91f6`

## 指摘内容と根拠

### 指摘内容

`_load_skill_overlays` 内のリポジトリ外参照チェック（`resolve().relative_to(repo_resolved)`）が、`if custom_skills_dir.is_symlink():`（210 行目）および `if entry.is_symlink():`（232 行目）の分岐内でのみ実行されている。

### 根拠

* 親ディレクトリである `<management_root>/custom` 自体がリポジトリ外を指すシンボリックリンク（例：`ln -s /tmp/outside management/custom`）であり、リンク先配下に `skills/aico-review.md` が存在する場合、`custom_skills_dir.is_symlink()` も `entry.is_symlink()` も `False` となる。
* その結果、`relative_to(repo_resolved)` が一度も評価されず、リポジトリ外のファイルがオーバーレイとして読み込まれて `.agents/skills/*/SKILL.md` へ注入される。
* また、`<management_root>/custom` が破損シンボリックリンクの場合は `custom_skills_dir.is_symlink()`・`exists()` ともに `False` となり、エラーも警告も出ず素通りする。

### 推奨修正案

* `custom_dir = mgmt / "custom"` がシンボリックリンクの場合は事前にリポジトリ内・実在を検証する。
* さらに `custom_skills_dir` が存在またはシンボリックリンクである場合は、`is_symlink()` の真偽によらず無条件に `custom_skills_dir.resolve().relative_to(repo_resolved)` を検証する（各 `entry` も無条件に `resolve().relative_to(repo_resolved)` を検証する）。
* `tests/test_daily_scripts.py` に親ディレクトリ `custom` シンボリックリンク脱出および破損リンクの回帰テストを追加する。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-06 人間承認）
* **理由**：親ディレクトリ `<management_root>/custom` 経由のリポジトリ外シンボリックリンク脱出および破損リンク素通りを防ぐセキュリティ・堅牢性上の必須修正のため。

## 修正内容

* **修正概要**：
  * `template/management/scripts/_lib/agents_sync.py` の `_load_skill_overlays` に親ディレクトリ `<management_root>/custom` のシンボリックリンク（リポジトリ外・破損リンク）検証を追加した。
  * `custom_skills_dir` および各 `entry` について `is_symlink()` の真偽によらず無条件に `resolve().relative_to(repo_resolved)` を検証するよう変更した。
  * `template/management/scripts/doctor.py` の `_sync_error_remediation` が `{mgmt_rel}/custom:` 起因のエラーも `custom/skills/` 修復案内へ分類するよう補強した。
  * `tests/test_daily_scripts.py`（`test_skill_overlay_review_regressions`）に親 `custom` 外部シンボリックリンクおよび破損リンクの回帰テストを追加した。
* **関連コミット**：作業ツリー未コミット差分（比較基点 `edb91f6`）
* **検証結果**：Linux / Python 3.14.4 で `python3 -m unittest discover -s tests -v` 全 52 件 OK

## 独立再確認結果

* **判定**：解消（`done`、2026-12-06 独立再確認）
* **確認根拠**：`agents_sync.py` の `_load_skill_overlays`（L191-243）で親 `custom` の外部／破損シンボリックリンク検証および `custom/skills`・各 `entry` への無条件 `resolve().relative_to(repo_resolved)` 検証を確認。`doctor.py` の `_sync_error_remediation`（L166-168）の親 `custom` エラー分類と `tests/test_daily_scripts.py`（`test_skill_overlay_review_regressions`）の回帰テストも実物照合済み。
* **実行環境**：独立ワーカー（`research`）による実物静的精読＋親セッション（Linux / Python 3.14.4）での `unittest` 52/52 OK・`doctor.py` OK
* **未確認事項**：ワーカー環境でのコマンド直接実行（サンドボックス制約）、Windows 実機検証
