---
id: implementation-round1-001-no-uv-pr-error-assertion-gap
title: uv 未導入環境で pr モード結合テストのエラー検証がスキップされる
status: done
created: 2026-12-24 13:31:18
updated: 2026-12-24 21:50:52
severity: minor
reviewer: worker-high
---

# uv 未導入環境で pr モード結合テストのエラー検証がスキップされる

## 対象

- 対象ファイル：`tests/test_daily_scripts.py`（2712〜2777 行および 2805〜2810 行、`test_doctor_detached_head_ci_env_and_mode_switching`）
- 比較基点：`main`（`3f3ee48`）

## 指摘内容と根拠

- **事象**：
  - GitHub Actions `pull_request`（2715〜2731 行）、GitHub Actions `merge_group`（2734〜2747 行）、GitLab CI `merge_request_event` / `CI_MERGE_REQUEST_IID`（2758〜2774 行）で、`doctor.py --strict --json` の終了コード検証が `if has_uv:` 内のみに置かれている。
  - `uv` 未導入環境（`has_uv == False`）では、`d["errors"]` も `uv` 以外の `d["warnings"]` も終了コードも検証されないため、万が一 `pr` モードで `ERROR` や鮮度以外の想定外 `WARN` が発生してもテストが通過する。
  - あわせて、`tools/aico doctor --mode pr --json`（2805〜2809 行）でも `d_cli_pr["errors"]` および終了コード（`uv` 導入時は `0`）の検証が行われていない。
- **根拠**：
  - `docs/04.user-guide/04.user-guide.md` 第 6 章の GitHub Actions / GitLab CI 最小構成例は `uv` 未導入を前提としており、`uv` 不在環境でテストが実行された場合に結合テストの実効性が低下する。
  - 既存の `test_doctor_detached_head_ci_env_and_mode_switching` では `if has_uv:` の外側で `data.mode` と「一覧の鮮度ドリフト:」非存在のみをアサートしている。
- **改善案**：
  - `if has_uv:` の有無にかかわらず、`self.assertEqual(d["errors"], [], d)` および `self.assertFalse([w for w in d["warnings"] if "uv コマンド" not in w], d["warnings"])`（または `has_uv` に応じた期待終了コードと警告内訳）を `p_gh_pr`・`p_gh_mg`・`p_gl_mr`・`p_cli_pr` で検証すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：`uv` 未導入環境でも `pr` モード結合テスト（`p_gh_pr`・`p_gh_mg`・`p_gl_mr`・`p_cli_pr`）が `ERROR` や `uv` 以外の想定外 `WARN` および期待終了コードを確実に検証できるようアサーションを強化する。

## 修正内容

- **修正概要**：`tests/test_daily_scripts.py` の `test_doctor_detached_head_ci_env_and_mode_switching` にメソッド内ヘルパー `_assert_pr_clean(proc, data, *, strict)` を追加し、`p_gh_pr`・`p_gh_mg`・`p_gl_mr`（2 ケース、`strict=True`）および `p_cli_pr`（`strict=False`）のすべてで `has_uv` に依存せず `data["data"]["mode"] == "pr"`・`data["errors"] == []`・`uv` 以外の `warnings` 空・期待終了コード（`0 if (not strict or has_uv) else 1`）を検証するよう強化した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消確認（`status: done`）
- **確認結果**：
  - `tests/test_daily_scripts.py` の `test_doctor_detached_head_ci_env_and_mode_switching`（2713〜2809 行）にて、`_assert_pr_clean(proc, data, *, strict)` により `p_gh_pr`・`p_gh_mg`・`p_gl_mr`（2 ケース、`strict=True`）および `p_cli_pr`（`strict=False`）のすべてで `data["data"]["mode"] == "pr"`・`data["errors"] == []`・`uv コマンド` 以外の `warnings` 空・期待終了コード（`0 if (not strict or has_uv) else 1`）が検証されていることを実物照合した。
  - `PATH` から `uv` を除外した状態で `test_doctor_detached_head_ci_env_and_mode_switching` を単独実行し、`uv` 未導入環境（`has_uv == False`）でも検証が機能して通過することを確認した。
  - `python3 -m unittest tests/test_daily_scripts.py -v` を実行し、全 26 件が通過した。
  - 補足：`_assert_pr_clean` の型注釈 `subprocess.CompletedProcess[str]` に対応する `import subprocess` が `tests/test_daily_scripts.py` 冒頭に未記載であるが、`from __future__ import annotations` により実行時の支障はない。
- **実行環境**：Linux（Ubuntu / Kernel 7.0.0-48-generic x86_64）、Python 3.14.4、uv 0.13.8、git 2.53.0
- **未確認事項**：Windows 11 実機での本修正差分単体の再実行（全 102 件の Linux / Windows 11 管理者・通常権限検証は親セッションで完了済み）および実際の GitHub Actions / GitLab CI ランナー上での実動作
