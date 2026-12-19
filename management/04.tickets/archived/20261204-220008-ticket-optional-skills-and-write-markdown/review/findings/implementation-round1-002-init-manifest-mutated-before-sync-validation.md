---
id: implementation-round1-002-init-manifest-mutated-before-sync-validation
title: init.py が sync 事前検証前に aico-manifest.json を書き換えてしまう
status: done
created: 2026-12-05 01:21:19
updated: 2026-12-05 11:02:09
severity: major
reviewer: worker-middle (inherit/research)
---

# init.py が sync 事前検証前に aico-manifest.json を書き換えてしまう

## 対象

* **ファイル**：`template/management/scripts/init.py`（L326-346）
* **比較基点**：`655550f`

## 指摘内容と根拠

`init.py` は `pr_template` については `save_manifest()` 前に存在・パス検証を行っているが、`apply_sync(new_ctx, only="all", dry_run=args.dry_run)`（L341）は `save_manifest()`（L327）および `pr_template` 作成（L330）の後に実行している。  
そのため、退避原本 `management/templates/optional-skills/<name>.md` が欠損した状態で `--enable-skills` を実行した場合や、`--tools` へ `claude` を追加した際に既存 `CLAUDE.md` の独自記述で `plan_sync()` が `AicoError` を送出した場合、`aico-manifest.json` だけが書き換わったまま失敗し、マニフェストとファイル群の不整合が残る。

**推奨修正案**：`save_manifest()` の前に `new_ctx` を組み立てて `plan_sync(new_ctx, only="all")` で事前検証し、同期前提エラーがある場合はマニフェスト・`pr_template` を一切書き換えずに終了する。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`・2026-12-05 人間承認）
* **理由**：`save_manifest()` 前に `plan_sync()` で事前検証することで、前提エラー時に `aico-manifest.json` だけ書き換わる不整合を防げるため修正する。

## 修正内容

* **修正概要**：`template/management/scripts/init.py` にて、`save_manifest()` および `pr_template` 書き込みの前に `new_ctx` を組み立てて `sync_plan = plan_sync(new_ctx, only="all")` による事前検証を実行し、同期前提エラー（退避原本欠損や `CLAUDE.md` 独自記述衝突等）があればマニフェストおよび `pr_template` を一切書き換えずに停止するよう修正した。  
* **変更ファイル**：`template/management/scripts/init.py`、`template/management/scripts/_lib/agents_sync.py`、`tests/test_daily_scripts.py`  
* **検証結果**：Linux（Python 3.14.4）にて `tests/test_daily_scripts.py::TestDailyScriptsEndToEnd::test_optional_skills_regression_empty_subdir_and_init_prevalidation` を追加し、退避原本欠損時の `--enable-skills` 失敗および `CLAUDE.md` 衝突時の `--tools claude,codex --pr-template ...` 失敗の双方で `aico-manifest.json`・`pr_template` が一切変更されないことを確認した（全 46 テスト OK）。  
* **関連コミット**：作業ブランチ `feature/20261204-220008-ticket-optional-skills-and-write-markdown` 上の未コミット差分（比較基点 `655550f`）

## 独立再確認結果

* **判定**：解消（`done`・2026-12-05 独立コンテキストワーカー実物照合）  
* **確認根拠**：`template/management/scripts/init.py` の `main()` にて `save_manifest()`・`pr_template` 書き込み前に `new_ctx` 組み立てと `plan_sync(new_ctx, only="all")` による読み取り専用事前検証を実施し、前提エラー時は一切のファイルを書き換えずに停止し、正常時は検証済み `sync_plan` をそのまま `apply_sync()` へ再利用する構造、および `tests/test_daily_scripts.py` の退避原本欠損・`CLAUDE.md` 衝突回帰テストを確認した。  
* **実行環境**：独立ワーカー静的実物照合（`view_file`）＋親セッション Linux / Python 3.14.4（全 46 テスト OK・`doctor.py` OK=9/WARN=0/ERROR=0）  
* **未確認事項**：サブエージェント環境でのシェル直接実行不可（動的検証は親セッション結果に依拠）、Windows 実機検証未実施
