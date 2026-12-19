---
id: design-round1-003-update-changed-files-counts-and-zero-entries
title: update_changed_files.py の counts 固定 4 キー保証と 0 件・Rename 時の仕様・検証観点が不足
status: done
created: 2026-12-14 21:42:43
updated: 2026-12-14 23:14:22
severity: minor
reviewer: worker-high
---

# update_changed_files.py の counts 固定 4 キー保証と 0 件・Rename 時の仕様・検証観点が不足

## 対象

* 比較基点：`0af0e18`（`main`）〜作業ツリー
* `management/04.tickets/20261211-080653-ticket-compact-script-json-and-dedup-output/plan.md`（L41・L78）
* `docs/03.spec/07.scripts.md`（L247）
* 参照：`template/management/scripts/_lib/git_utils.py`（L13-18・L144-185）

## 指摘内容と根拠

* `docs/03.spec/07.scripts.md` L247 および `plan.md` L41 は `"counts": {"A": int, "M": int, "D": int, "R": int}` を定義しているが、0 件時や一部種別のみ発生時に `0` 値のキーも固定で全 4 キー出力するか（疎な辞書にしないか）、および 0 件かつ `--dry-run` / `--verbose` 指定時に `data.entries` を `[]` で出力するかが明記されていない。
* また、`plan.md` L78 の `tests/test_daily_scripts.py` 検証観点には Rename（`R` 計上）および 0 件時の `counts` 境界値テストが含まれておらず、`test_daily_scripts.py` L401 の既存コメント（`including rename`）に対して検証が抜ける懸念がある。
* **推奨修正案**：`plan.md` L41（必要に応じ `07.scripts.md` L247）に、0 件時を含め `counts` は常に `A` / `M` / `D` / `R` の全 4 キーを初期値 `0` で固定出力すること（`sum(counts.values()) == count`）と 0 件時の `--dry-run` / `--verbose` で `"entries": []` を出力することを明記し、`plan.md` L78 に変更 0 件時・Rename 発生時のテスト観点を追加すること。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-14）
* **理由**：`counts` 固定 4 キー保証・0 件時の `entries: []`・Rename 検証観点を明文化し実装とテストの抜け漏れを防ぐため。

## 修正内容

* `management/04.tickets/20261211-080653-ticket-compact-script-json-and-dedup-output/plan.md`（3 節・検証方針 `tests/test_daily_scripts.py`）および `docs/03.spec/07.scripts.md`（4.3 節 `update_changed_files.py` 動作仕様）を更新した（関連コミット：未コミット作業ツリー）。
  * 0 件時を含め `counts` は常に `A` / `M` / `D` / `R` の全 4 キーを初期値 `0` で固定出力すること（`sum(counts.values()) == count`）、0 件時の `--dry-run` / `--verbose` では `data.entries` を空配列 `[]` で出力すること、および変更 0 件時・Rename 発生時（`R` 計上）の検証観点を明記した。
* 検証結果：`python3 -m unittest tests/test_user_guide.py -v`（9/9 OK）、更新文書の `check_utf8_lf` エラー 0 件・`check_markdown_structure` 警告 0 件・禁止語なし。

## 独立再確認結果

* **判定**：解消（`done`、独立ワーカー `worker-high` による実物照合・2026-12-14）
* **確認根拠**：`plan.md`（L41・L78）および `docs/03.spec/07.scripts.md`（L246-247）に、0 件時を含め `counts` の全 4 キー（`A`/`M`/`D`/`R`）を初期値 `0` で固定出力する仕様（`sum(counts.values()) == count`）、0 件時の `--dry-run`/`--verbose` での `"entries": []` 出力、および 0 件・Rename（`R` 計上）テスト観点が明記され、`_lib/git_utils.py`・`update_changed_files.py` と整合していることを確認。新規指摘なし。
* **実行環境・未確認事項**：Linux / Python 3.14.4（`tests/test_user_guide.py` 9/9 OK、Markdown 品質検査エラー/警告 0 件）。`design` フェーズのため実装反映後の自動テスト（Linux / Windows 11 VM）は次工程 `implementation` で実施予定。
