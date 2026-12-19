---
id: implementation-round1-002-installer-optional-skills-precheck-copy-mismatch
title: installer/install.py・upgrade.py で事前検査とファイルコピー走査の範囲に不整合がある
status: done
created: 2026-12-13 22:18:23
updated: 2026-12-14 00:53:18
severity: minor
reviewer: worker-high
---

# installer/install.py・upgrade.py で事前検査とファイルコピー走査の範囲に不整合がある

## 対象

* 比較基点：`8483131`（`main`）〜作業ツリー
* `installer/install.py`（L134-153・L200-244・L519-534・L551-557）
* `installer/upgrade.py`（L174-193・L236-276・L531-534・L606-609）

## 指摘内容と根拠

* **非 `aico-*` ファイルの事前 UTF-8/BOM 検査漏れ**：`install.py`（L134-262）および `upgrade.py`（L174-289）は `skill_names` および `aico-*` に一致するエントリのみを事前 UTF-8/BOM 検証する一方、Step 1（`install.py` L531-534）および Step 2c `_mirror_tree`（`upgrade.py` L606-609）は `templates/optional-skills/` 配下の全ファイルを無条件に `decode("utf-8")` する。そのため、非 `aico-*` の非 UTF-8 ファイルが混入すると事前検証を通過し、他ファイル書き換え後に `UnicodeDecodeError` で途中停止する。
* **ディレクトリ型シンボリックリンクの事前許可と `rglob("*")` の不一致**：事前検証の `_walk` はリポジトリ内の有効なディレクトリシンボリックリンクを `iterdir()` で再帰収集する一方、`install.py` L519 の `mgmt_src.rglob("*")` および `upgrade.py` L531 の `src_dir.rglob("*")` はディレクトリシンボリックリンク配下を辿らない。これにより `.agents/skills/` 側へ展開されるのに `management/templates/optional-skills/` 側へコピーされない不整合が生じ得る。
* **禁止拡張子エラーの二重計上**：`install.py` L146-152 および `upgrade.py` L186-192 で `FORBIDDEN_SCRIPT_EXTS` 検出後に `continue` しないため、`aico-*.py` のようなファイルで禁止拡張子エラーと「種別が不正」エラーが重複出力される。
* **推奨修正案**：事前検査とコピー走査の対象範囲（非 `aico-*` ファイルの UTF-8/BOM 検査または対象整合、およびディレクトリシンボリックリンクの扱い）を一致させ、`FORBIDDEN_SCRIPT_EXTS` 検出時に `continue` して重複エラーを抑止すること。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-14）
* **理由**：事前検証とコピー走査の不整合による途中失敗やディレクトリリンク不整合、禁止拡張子エラーの二重計上を解消し、`install.py`・`upgrade.py` の fail-closed 性を高めるため。

## 修正内容

* `installer/install.py` および `installer/upgrade.py` を修正し、事前検証とコピー走査の不整合を解消した（stdlib-only / standalone 制約維持、関連コミット：未コミット作業ツリー）。
  * 共通再帰ヘルパー `_walk_optional_dir` と祖先・自己循環ガード `_is_same_or_ancestor` を導入し、非 `aico-*` エントリを含む `optional-skills/` 配下全体へシンボリックリンク・`scripts/`・禁止拡張子・不正種別・UTF-8/BOM の事前検証を統一適用した。
  * 解決ヘルパーから全コピー対象マップ（`all_copy_files`）を返し、`install.py` Step 1b および `upgrade.py` Step 2c（`_mirror_tree`）のコピー走査を事前検証結果へ一本化することで、リポジトリ内有効ディレクトリシンボリックリンクの扱いを事前検証・コピー・展開・`_lib/agents_sync.py` 間で完全一致させた（`--dry-run` 時の既存リンク置換検知も補完）。
  * `FORBIDDEN_SCRIPT_EXTS`・`scripts/` 検出時に `continue` することで、禁止拡張子エラーと「種別が不正」エラーの二重計上を抑止した。
* 検証結果：Linux（Python 3.14.4）65/65 OK、Windows 11 VM（管理者権限 / Python 3.15.2 / `uv` 0.13.10）65/65 OK、Windows 11 VM（通常ユーザー `gsudo -i Medium`）OK（シンボリックリンク権限 `WinError 1314` のみ仕様通りスキップ）。

## 独立再確認結果

* **判定**：解消（`done`、独立ワーカー `worker-high` による実物照合・2026-12-14）
* **確認根拠**：`installer/install.py`・`installer/upgrade.py` の `_walk_optional_dir`・`_is_same_or_ancestor`・`all_copy_files` 一本化・`--dry-run` 既存リンク置換検知・`FORBIDDEN_SCRIPT_EXTS` `continue` および stdlib-only 制約維持を実物照合し、`_lib/agents_sync.py`・`doctor.py` との整合と Linux 65/65 OK を確認。新規指摘なし。
* **実行環境・未確認事項**：独立ワーカーは Linux / Python 3.14.4（65/65 OK）。ワーカーからは Windows 実機および実ネットワーク HTTPS 取得は未確認（親セッションにて Windows 11 VM 管理者 65/65 OK・一般 `gsudo -i Medium` OK を実測済み）。
