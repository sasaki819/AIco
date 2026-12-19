---
id: design-round1-002-doctor-remediations-omit-when-empty
title: doctor.py の data.remediations 省略条件について remediation 空文字のエラーのみ存在するケースの記述が曖昧
status: done
created: 2026-12-14 21:42:43
updated: 2026-12-14 23:14:22
severity: minor
reviewer: worker-high
---

# doctor.py の data.remediations 省略条件について remediation 空文字のエラーのみ存在するケースの記述が曖昧

## 対象

* 比較基点：`0af0e18`（`main`）〜作業ツリー
* `management/04.tickets/20261211-080653-ticket-compact-script-json-and-dedup-output/plan.md`（L30・L76）
* 参照：`docs/03.spec/07.scripts.md`（L294）、`template/management/scripts/doctor.py`（L201-215・L514-853）

## 指摘内容と根拠

* `plan.md` L30 は「修復案内（`remediation`）が必要な問題項目が存在する場合のみ、`data.remediations`（...）を出力する（問題なし時はキーごと省略する）」と記載している。
* 現行 `template/management/scripts/doctor.py` では、カテゴリ 5・6 の多くの `ERROR` 項目（L514・L517・L621・L631・L691・L725・L738-853 等）が `remediation=""`（空文字）で登録されている。そのため「`ERROR` ありだが `remediation` を持つ項目が 0 件」の状態が生じ得る。
* 現行の括弧書き「問題なし時はキーごと省略する」だけでは、`if warn_msgs or error_msgs:` で判定して `"remediations": {}` を出力する実装誤りを誘発する恐れがある。なお、`data.remediations` のキー（`[カテゴリ] メッセージ`）の一意性は全 7 カテゴリで衝突しないことを確認済みである。
* **推奨修正案**：`plan.md` L30 および L76 に「非空の `remediation` を持つ `WARN` / `ERROR` 項目が 1 件以上ある場合のみ `data.remediations` を出力し、問題なし時および全問題項目の `remediation` が空の時はキーごと省略する（`if remediations:`）」と明記すること。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-14）
* **理由**：`remediation` が空文字の `ERROR` のみ存在するケースで空辞書 `{}` が出力される誤実装を防ぐため。

## 修正内容

* `management/04.tickets/20261211-080653-ticket-compact-script-json-and-dedup-output/plan.md`（2 節・検証方針 `tests/test_daily_scripts.py`）および `docs/03.spec/07.scripts.md`（5 節 既定 `--json` 出力仕様）を更新した（関連コミット：未コミット作業ツリー）。
  * 非空の `remediation` を持つ `WARN` / `ERROR` 項目が 1 件以上存在する場合のみ `data.remediations` を出力し、問題なし時および全問題項目の `remediation` が空の時はキーごと省略する（`if remediations:`）旨とテスト観点を明記した。
* 検証結果：`python3 -m unittest tests/test_user_guide.py -v`（9/9 OK）、更新文書の `check_utf8_lf` エラー 0 件・`check_markdown_structure` 警告 0 件・禁止語なし。

## 独立再確認結果

* **判定**：解消（`done`、独立ワーカー `worker-high` による実物照合・2026-12-14）
* **確認根拠**：`plan.md`（L30・L76）および `docs/03.spec/07.scripts.md`（L294）に、非空 `remediation` を持つ `WARN` / `ERROR` 項目が 1 件以上ある場合のみ `data.remediations` を出力し、問題なし時および全問題項目の `remediation` が空の時はキーごと省略する旨が明記され、`doctor.py`・`upgrade.py` Step 5 と整合していることを確認。新規指摘なし。
* **実行環境・未確認事項**：Linux / Python 3.14.4（`tests/test_user_guide.py` 9/9 OK、Markdown 品質検査エラー/警告 0 件）。`design` フェーズのため実装反映後の自動テスト（Linux / Windows 11 VM）は次工程 `implementation` で実施予定。
