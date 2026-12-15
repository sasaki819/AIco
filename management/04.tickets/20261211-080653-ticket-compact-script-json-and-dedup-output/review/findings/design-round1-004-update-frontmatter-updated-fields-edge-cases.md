---
id: design-round1-004-update-frontmatter-updated-fields-edge-cases
title: update_frontmatter.py の updated_fields における欠損キー --set-null と双方向・--supersedes 対象範囲の明確化
status: done
created: 2026-12-14 21:42:43
updated: 2026-12-14 23:14:23
severity: minor
reviewer: worker-high
---

# update_frontmatter.py の updated_fields における欠損キー --set-null と双方向・--supersedes 対象範囲の明確化

## 対象

* 比較基点：`0af0e18`（`main`）〜作業ツリー
* `docs/03.spec/07.scripts.md`（L237）
* `management/04.tickets/20261211-080653-ticket-compact-script-json-and-dedup-output/plan.md`（L42・L78）
* 参照実装：`template/management/scripts/update_frontmatter.py`（L121-129・L169-171・L240-270）

## 指摘内容と根拠

* 現行 `update_frontmatter.py` L129・L169 では、既存記録で任意キー（例：`parent`）が欠落していた場合に `--set-null parent` を実行すると `new_data["parent"] = None` が設定され、ファイル書き換えが行われる。この際 `old_data.get(k) != new_data.get(k)` で比較すると `None != None`（`False`）となり、`updated_fields` から `"parent": null` が脱落するため、`k not in old_data or old_data[k] != new_data[k]` の仕様明記が必要である。
* また、双方向参照同期（`parent`↔`children` 等）および `--supersedes` 指定時は対向レコードも同時更新される（例：`new_adr` が既に `status: accepted` のまま `--supersedes old_adr` を指定した場合、対象記録は変更なしだが `old_adr` は `changed_files` に含まれる）。`updated_fields` が `--file` 対象記録のみの差分であり、対向記録の更新有無はトップレベル `changed_files` で確認する点が曖昧である。
* **推奨修正案**：`docs/03.spec/07.scripts.md` L237 および `plan.md` L42 に、`updated_fields` は `--file` 対象記録の更新前後差分（欠損キーへの `--set-null` 等による新規付与を含む）のみを対象とし、双方向同期・`--supersedes` による対向記録の変更はトップレベル `changed_files` で確認する旨を追記し、同観点のテストを `plan.md` L78 へ加えること。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-14）
* **理由**：欠損キーへの `--set-null` 脱落および双方向・`--supersedes` 対向更新の扱いに関する仕様の曖昧さを解消するため。

## 修正内容

* `management/04.tickets/20261211-080653-ticket-compact-script-json-and-dedup-output/plan.md`（3 節・検証方針 `tests/test_daily_scripts.py`）および `docs/03.spec/07.scripts.md`（4.3 節 `update_frontmatter.py` JSON 出力仕様）を更新した（関連コミット：未コミット作業ツリー）。
  * `updated_fields` は `--file` 対象記録の更新前後差分（欠損キーへの `--set-null` 等による新規付与 `k not in old_data or old_data[k] != new_data[k]` を含む）のみをスキーマ順で出力し、変更なし時は `{}`、双方向同期・`--supersedes` による対向記録の変更はトップレベル `changed_files` で確認する旨と検証観点を明記した。
* 検証結果：`python3 -m unittest tests/test_user_guide.py -v`（9/9 OK）、更新文書の `check_utf8_lf` エラー 0 件・`check_markdown_structure` 警告 0 件・禁止語なし。

## 独立再確認結果

* **判定**：解消（`done`、独立ワーカー `worker-high` による実物照合・2026-12-14）
* **確認根拠**：`plan.md`（L42・L78）および `docs/03.spec/07.scripts.md`（L237）に、`updated_fields` は `--file` 対象記録の更新前後差分（欠損キーへの `--set-null` 等による新規付与 `k not in old_data or old_data[k] != new_data[k]` を含む）のみを対象とし、変更なし時は `{}`、双方向同期・`--supersedes` による対向記録の変更は `changed_files` で確認する旨と検証観点が明記され、`update_frontmatter.py`・`_lib/validation.py` と整合していることを確認。新規指摘なし。
* **実行環境・未確認事項**：Linux / Python 3.14.4（`tests/test_user_guide.py` 9/9 OK、Markdown 品質検査エラー/警告 0 件）。`design` フェーズのため実装反映後の自動テスト（Linux / Windows 11 VM）は次工程 `implementation` で実施予定。
