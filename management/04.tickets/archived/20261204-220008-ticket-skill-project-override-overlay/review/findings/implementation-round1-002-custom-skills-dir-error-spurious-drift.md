---
id: implementation-round1-002-custom-skills-dir-error-spurious-drift
title: custom/skills 自体の異常時に doctor.py が既存オーバーレイ付き全スキルへ誤ドリフトを連鎖出力する
status: done
created: 2026-12-06 01:16:41
updated: 2026-12-06 08:04:58
severity: major
reviewer: Independent Implementation Reviewer (research)
---

# custom/skills 自体の異常時に doctor.py が既存オーバーレイ付き全スキルへ誤ドリフトを連鎖出力する

## 対象

* 対象ファイル：`template/management/scripts/_lib/agents_sync.py:206-226`（`_load_skill_overlays`）、`template/management/scripts/_lib/agents_sync.py:375-425`（`_plan_skills_and_overlays`）
* 比較基点：`edb91f6`

## 指摘内容と根拠

### 指摘内容

`<management_root>/custom/skills`（および親 `custom`）自体がファイル・外部シンボリックリンク・破損リンク等の不正状態である場合、`doctor.py` Category 4 がディレクトリエラーに加えて既存オーバーレイ注入済みの全スキルに対する誤ドリフト ERROR を連鎖出力する。

### 根拠

* 個別ファイルエラー時は `errored_skills.add(entry.stem)` して `_plan_skills_and_overlays` 側で該当スキルをスキップし、`doctor.py` での誤ドリフト出力を抑止している。
* しかし `custom_skills_dir` 自体の検証失敗箇所（214 / 218 / 223 行目）では、`errored_skills` が空集合 `set()` のまま `return` されている。
* その結果、既にオーバーレイが注入されているスキル群に対して `doctor.py`（`collect_errors=True`）が「オーバーレイ除去が必要」と誤判定し、`.agents/skills/`・`.claude/skills/`・`.github/skills/` 全般に偽陽性の `同期ドリフト` ERROR（実行しても fail-closed で失敗する `sync_agents` 案内付き）を大量出力する。

### 推奨修正案

* `custom_dir` / `custom_skills_dir` 自体の検証失敗時は `errored_skills = set(valid_target_skills)` を返却し、ディレクトリエラーのみを的確に報告して既存オーバーレイへの誤ドリフト出力を抑止する。
* 回帰テストで既存オーバーレイ注入済み状態＋不正 `custom/skills`（ファイル化／外部リンク等）に対する `doctor.py` 出力を検証する。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-06 人間承認）
* **理由**：`custom/skills` ディレクトリ異常時に既存オーバーレイ付き全スキルへ偽陽性ドリフトが大量連鎖するのを防ぎ、`doctor.py` の診断精度と修復案内の正確性を保つため。

## 修正内容

* **修正概要**：
  * `template/management/scripts/_lib/agents_sync.py` の `_load_skill_overlays` において、`custom` / `custom/skills` ディレクトリ自体の検証失敗時（リポジトリ外リンク・破損リンク・通常ファイル）に `errored_skills = set(valid_target_skills)` を返すよう修正し、既存オーバーレイ注入済みスキル群への偽陽性 `同期ドリフト` 連鎖を抑止した。
  * `tests/test_daily_scripts.py`（`test_skill_overlay_review_regressions`）に通常ファイル・外部リンク・破損リンク時の偽陽性ドリフト非発生を確認する回帰テストを追加した。
* **関連コミット**：作業ツリー未コミット差分（比較基点 `edb91f6`）
* **検証結果**：Linux / Python 3.14.4 で `python3 -m unittest discover -s tests -v` 全 52 件 OK

## 独立再確認結果

* **判定**：解消（`done`、2026-12-06 独立再確認）
* **確認根拠**：`agents_sync.py` の `_load_skill_overlays`（L202, L206, L216, L219, L223）の全 5 異常返却経路で `set(valid_target_skills)` が返却され、`_plan_skills_and_overlays`（L382, L414）で該当スキルの計画更新がスキップされ偽陽性 `同期ドリフト` が抑止されることを確認。`tests/test_daily_scripts.py`（`test_skill_overlay_review_regressions`）の 3 パターン回帰テストも照合済み。
* **実行環境**：独立ワーカー（`research`）による実物静的精読＋親セッション（Linux / Python 3.14.4）での `unittest` 52/52 OK・`doctor.py` OK
* **未確認事項**：ワーカー環境でのコマンド直接実行（サンドボックス制約）、Windows 実機検証
