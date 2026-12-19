---
id: implementation-round1-005-upgrade-precheck-optional-skill-unicode-error
title: upgrade.py 事前検査が有効オプショナルスキル SKILL.md の UnicodeDecodeError を素通りさせる
status: done
created: 2026-12-06 01:16:41
updated: 2026-12-06 08:04:58
severity: minor
reviewer: Independent Implementation Reviewer (research)
---

# upgrade.py 事前検査が有効オプショナルスキル SKILL.md の UnicodeDecodeError を素通りさせる

## 対象

* 対象ファイル：`installer/upgrade.py:726-738`
* 比較基点：`edb91f6`

## 指摘内容と根拠

### 指摘内容

`installer/upgrade.py` Step 1 末尾の事前検証ループが `UnicodeDecodeError` を `pass` しているため、有効オプショナルスキル `SKILL.md` が非 UTF-8 破損状態のとき Step 2・Step 4a 書き込み後の Step 4b `sync_agents.py` で途中失敗し半更新状態になる。

### 根拠

* 事前検証ループは `set(template_core_skills) | enabled_opt_skills` を検査するが、`except UnicodeDecodeError: pass` としている。
* コアスキルは Step 2b で新原本により上書き修復されるため Step 4 で通過するが、有効オプショナルスキル（例：`.agents/skills/aico-feedback/SKILL.md`）は Step 2b の上書き対象外であるため、Step 2（`AGENTS.md`・`scripts/` 等）および Step 4a（`aico-manifest.json`）を更新した後に Step 4b の `sync_agents.py`（`agents_sync.py:369` の `read_text_utf8`）で初めて失敗する。

### 推奨修正案

* `skill_name in enabled_opt_skills` の既存 `SKILL.md` で `UnicodeDecodeError` が発生した場合は `pass` せず `UpgradeError` で事前停止させ、fail-closed の一貫性を保つ。
* `tests/test_lifecycle.py` に有効オプショナルスキル非 UTF-8 破損時のアップグレード事前停止テストを追加する。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-06 人間承認）
* **理由**：有効オプショナルスキル `SKILL.md` の非 UTF-8 破損時に Step 4 まで進んで半更新状態になるのを防ぎ、fail-closed 事前検証の一貫性を高めるため。

## 修正内容

* **修正概要**：
  * `installer/upgrade.py` の Step 1 末尾事前検証ループにおいて、`skill_name in enabled_opt_skills` の既存 `SKILL.md` で `UnicodeDecodeError` が発生した場合は `pass` せず `UpgradeError` を送出してファイル書き換え前に fail-closed 停止するよう修正した。
  * `tests/test_lifecycle.py`（`test_upgrade_protects_custom_skills_base_compares_core_and_reinjects_overlay` Step 5）に有効オプショナルスキル非 UTF-8 破損時の無変更事前停止テストを追加した。
* **関連コミット**：作業ツリー未コミット差分（比較基点 `edb91f6`）
* **検証結果**：Linux / Python 3.14.4 で `python3 -m unittest discover -s tests -v` 全 52 件 OK

## 独立再確認結果

* **判定**：解消（`done`、2026-12-06 独立再確認）
* **確認根拠**：`installer/upgrade.py` Step 1 末尾事前検証ループ（L735-748）で `skill_name in enabled_opt_skills` の `UnicodeDecodeError` が `UpgradeError` となりファイル書き換え前に fail-closed 停止することを確認。`tests/test_lifecycle.py` Step 5 の無変更事前停止テストも照合済み。
* **実行環境**：独立ワーカー（`research`）による実物静的精読＋親セッション（Linux / Python 3.14.4）での `unittest` 52/52 OK・`doctor.py` OK
* **未確認事項**：ワーカー環境でのコマンド直接実行（サンドボックス制約）、Windows 実機検証
