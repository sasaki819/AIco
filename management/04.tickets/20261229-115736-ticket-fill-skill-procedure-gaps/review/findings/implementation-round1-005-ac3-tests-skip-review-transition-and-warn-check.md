---
id: implementation-round1-005-ac3-tests-skip-review-transition-and-warn-check
title: AC 3 テスト（#19・#6）の再確認遷移・--committed-only 警告検証の省略
status: done
created: 2027-01-01 23:27:55
updated: 2027-01-02 01:45:54
severity: minor
reviewer: worker-high
---

# AC 3 テスト（#19・#6）の再確認遷移・--committed-only 警告検証の省略

## 対象

- **対象ファイル**：`tests/test_daily_scripts.py:8232, 8709-8736`
- **比較基点**：`1eac0d5 (+uncommitted)`

## 指摘内容と根拠

AC 3 の模擬リポジトリ手順検証 19 件のうち、次の 2 か所で、スキル記載手順またはスクリプト戻り値の検証が一部省略されている。

- **`#19`（`spec_changed_reopen_with_force` 分岐）での再確認手順の省略**：`template/.agents/skills/aico-ticket-close/SKILL.md:58` および `docs/03.spec/04.branching.md:116` は、仕様・AC 変更時は「4. 完了後に PR / MR で修正を求められた場合」と同様に、取り込みコミット・`plan.md` と AC 更新・修正・検証・**再確認**を行ってから完了を確定し直す手順を要求している。  
  しかし `tests/test_daily_scripts.py:8709-8736` は、指摘記録・`fixing`・`re-reviewing`・再確認記録を経由せず `self._complete` を直接呼んで完了させており、`#3` のテストとは別経路でレビュー遷移を省いている。
- **`#6`（`--committed-only` 実行）での `WARN` 出力未検証**：`tests/test_daily_scripts.py:8232` は未コミット変更が残る作業ツリーで `self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"], "--committed-only")` を呼んでおり、`self._ok` は終了コード `0` のみを確認するため、`update_changed_files.py:92-95, 134` が返す `status == "warn"` と警告文言を検証していない。

| 根拠箇所 | 確認した事実 |
| :--- | :--- |
| `tests/test_daily_scripts.py:8709-8736` | `spec_changed_reopen_with_force` で `--force` 遷移と `plan.md` / AC 更新後にレビュー遷移を経ず `self._complete` を直接呼んでいる |
| `tests/test_daily_scripts.py:8232` | `--committed-only` 実行の戻り値 `status` / `warnings` を確認せず `self._ok` のみ実行している |
| `template/management/scripts/update_changed_files.py:92-95, 134` | 未コミット変更残存＋`--committed-only` 時に `status="warn"` と警告メッセージを返す |

**推奨修正**：

- `spec_changed_reopen_with_force` へ、人間レビュー指摘記録・修正・再確認の遷移（`#3` の `test_local_update_reopen_completed_ticket_before_pr_merge` と同形）を組み込み、手順書どおりに完了確定し直せることを直接確認する。
- `test_local_update_cancel_changed_files_after_records_only_import` で `--committed-only` 実行結果の `status == "warn"` と `warnings` の存在を検証する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-02）
- **理由**：`#19`（`spec_changed_reopen_with_force`）で再確認遷移、`#6` で `--committed-only` 実行時の `status == "warn"` と `warnings` を検証し AC 3 の網羅性を高めるため。

## 修正内容

- **変更対象**：`tests/test_daily_scripts.py`
- **修正概要**：`test_pr_only_close_deliverable_conflict_two_branches`（`spec_changed_reopen_with_force` 分岐）へ人間レビュー指摘記録・`fixing`・`re-reviewing`・再確認記録の遷移および再確認後の状態確認を組み込んだ。
- **警告検証の追加**：`test_local_update_cancel_changed_files_after_records_only_import` で `--committed-only` 実行時の戻り値 JSON を検証し、`status == "warn"` かつ `warnings` が空でないことを確認した。
- **コミット状態**：作業ブランチ未コミット（独立再確認後にコミット予定）。

## 独立再確認結果

- **判定**：解消（`status: done`・2027-01-02）
- **確認内容**：
  - `tests/test_daily_scripts.py:8729-8753`（`spec_changed_reopen_with_force`）で、指摘登録・`fixing`・`plan.md` / AC 更新・`re-reviewing`・`status=done`・再確認記録・`rebuild_reviews`・`self._assert_next(..., self.RECHECK, self.CLOSE)`・`self._complete`・`self._assert_doctor_strict`・統合後の `changed_files` 検証までが組み込まれていることを確認した。
  - `tests/test_daily_scripts.py:8232-8234`（`#6`）で、`--committed-only` 実行結果の `status == "warn"` および `warnings` が空でないことの検証が追加され、`update_changed_files.py:92-95, 134` の実仕様と一致することを確認した。
  - `test_local_update_cancel_changed_files_after_records_only_import` および `test_pr_only_close_deliverable_conflict_two_branches` を含む対象 3 テストが通過（`Ran 3 tests in 8.931s / OK`）することを確認した。
- **実行環境**：Linux / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）での検証・全件テストスイート再実行（親側で並列実施中）
