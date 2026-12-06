---
id: implementation-round1-003-core-skill-bom-infinite-drift-loop
title: 既存コア SKILL.md への UTF-8 BOM 混入時に sync_agents.py が無限ドリフトループとミラー伝播を起こす
status: done
created: 2026-12-06 01:16:41
updated: 2026-12-06 08:04:58
severity: major
reviewer: Independent Implementation Reviewer (research)
---

# 既存コア SKILL.md への UTF-8 BOM 混入時に sync_agents.py が無限ドリフトループとミラー伝播を起こす

## 対象

* 対象ファイル：`template/management/scripts/_lib/agents_sync.py:404-425`（および `template/management/scripts/_lib/fs.py:30-35, 55-76`）
* 比較基点：`edb91f6`

## 指摘内容と根拠

### 指摘内容

既存のコア `.agents/skills/aico-*/SKILL.md` に UTF-8 BOM（`\ufeff`）が混入した場合、`sync_agents.py` が BOM を保持したまま書き戻し・ミラー伝播してしまい、`sync_agents.py --check` が永遠に解消しない無限ドリフトループに陥る。

### 根拠

* `read_text_utf8(dst_md)` は `path.read_text(encoding="utf-8")` を呼ぶため、先頭の UTF-8 BOM（`\ufeff`）が文字列に残る。
* `remove_override_block` / `upsert_override_block` も `\ufeff` を保持したまま `expected_content` を返す。
* 一方、`_file_matches_text(dst_md, expected_content)` は `raw.startswith(b"\xef\xbb\xbf")` で必ず `False` を返すため、`plan.writes` に `\ufeff` 付きの `expected_content` が積まれ、`write_text_atomic` が BOM を再度ディスクへ書き戻し、さらに `.claude/skills/`・`.github/skills/` へも BOM をミラー伝播させる。
* その結果、`sync_agents.py` を何度実行しても `--check` が終了コード 1 のまま解消せずべき等性を満たさない。

### 推奨修正案

* コア `SKILL.md` 読み込み時に CRLF 正規化と同様に `existing_text = existing_text.removeprefix("\ufeff")` で BOM を除去して正規化書き戻しする（または `check_utf8_lf` で fail-closed とする）。正規化書き戻しを採用すれば、`doctor.py` Category 4 が BOM をドリフト検知した後に `sync_agents.py` で自動修復・ミラー浄化でき、べき等性も保たれる。
* 非 `aico-*` 独自スキルのミラー時（`agents_sync.py:330`）の扱いもあわせて確認し、回帰テストを追加する。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-06 人間承認）
* **理由**：既存コア `SKILL.md` への UTF-8 BOM 混入時に `sync_agents.py` が無限ドリフトループとミラー伝播を起こすべき等性違反を解消するため。

## 修正内容

* **修正概要**：
  * `template/management/scripts/_lib/agents_sync.py` の `_plan_skills_and_overlays` において、既存コア `SKILL.md`・既存オプショナル `SKILL.md`・テンプレート・`effective_skills` 初期読み込み時に `.removeprefix("\ufeff")` で UTF-8 BOM を正規化除去するよう修正した。
  * これにより BOM 混入時の無限ドリフトループと `.claude/skills/`・`.github/skills/` への BOM 伝播を解消し、1 回の `sync_agents.py` 実行で浄化・収束するべき等性を確保した。
  * `tests/test_daily_scripts.py`（`test_skill_overlay_review_regressions`）に BOM 混入→検知→浄化→`--check` 収束の回帰テストを追加した。
* **関連コミット**：作業ツリー未コミット差分（比較基点 `edb91f6`）
* **検証結果**：Linux / Python 3.14.4 で `python3 -m unittest discover -s tests -v` 全 52 件 OK

## 独立再確認結果

* **判定**：解消（`done`、2026-12-06 独立再確認）
* **確認根拠**：`agents_sync.py` の `_plan_skills_and_overlays`（L335, L369, L385, L417）の 4 箇所で `.removeprefix("\ufeff")` が適用され、BOM 混入時の 1 パス浄化・ミラー伝播防止・`--check` 収束（べき等性）を確認。`tests/test_daily_scripts.py`（`test_skill_overlay_review_regressions`）の回帰テストも照合済み。
* **実行環境**：独立ワーカー（`research`）による実物静的精読＋親セッション（Linux / Python 3.14.4）での `unittest` 52/52 OK・`doctor.py` OK
* **未確認事項**：ワーカー環境でのコマンド直接実行（サンドボックス制約）、Windows 実機検証
