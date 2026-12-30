---
id: implementation-round1-012-precheck-before-write-not-covered-by-tests
title: 書き込む前の検証を外しても、自動テストが失敗しない
status: done
created: 2026-12-29 20:52:22
updated: 2026-12-29 23:17:40
severity: minor
reviewer: worker-high
---

# 書き込む前の検証を外しても、自動テストが失敗しない

## 対象

- `tests/test_daily_scripts.py`：`TestRecordUpdates`、5300 行（`TestDoctorUnreadableFiles.test_other_scripts_stop_and_name_the_file`）、`TestDoctorSelfReferences`
- `template/management/scripts/update_frontmatter.py`：236 行（`write_back(dry_run=True)`）、131 行
- `template/management/scripts/doctor.py`：1092 行（`listed_by` から自分自身を除く処理）
- 比較基点：`ecf430d`

## 指摘内容と根拠

写しで実装をわざと壊し、対応するテストが失敗するかを確かめた。  
次の変更では、テストがすべて通った。

| 壊した箇所 | 実行したテスト | 実際の影響 |
| :--- | :--- | :--- |
| `update_frontmatter.py` の `write_back(dry_run=True)`（書き込む前に、相手の記録も確かめる処理）を消す | `TestRecordUpdates`・`TestDoctorUnreadableFiles`（11 件） | 途中まで書き込まれる（下の再現） |
| `doctor.py` の `listed_by` に、自分自身も含める | `TestDoctorSelfReferences`・`TestDoctorIntegrationPolicy`（8 件） | 自己参照と親子の片側だけの記録が重なったときの案内が、`init --sync-refs` で直せる場合にも「親子関係が競合している」に変わる（実行して確認） |
| `update_frontmatter.py` の `--set` で、今と同じ値なら検証しない条件を消す | `TestRecordUpdates`・`TestPolicyProcedures`（56 件） | 壊れた参照を、同じ値のまま指定した場合に停止する（実行して確認） |
| `doctor.py` の `_unlink_remediation()` で、空白を含むパスを引用符で囲む処理を消す | `TestDoctorSelfReferences`・`TestRecordUpdates`（6 件） | 管理ルートの名前に空白がある場合に、案内したコマンドをそのまま実行できない（コードを読んだ判断で、実行では未確認） |

特に重要なのは、1 つ目である。

### 1 つ目の再現

読み込めない議事録があるリポジトリで、チケットへ `--remove adrs=<ID>` を実行した。`--set-null parent` でも同じ結果だった。

- **今の実装**：終了コード `1` で停止し、どのファイルも変わらない。
- **壊した実装**：終了コード `1` で停止するが、対象のチケットは書き換わり、相手の ADR には参照が残る。

`test_other_scripts_stop_and_name_the_file` は、相手の記録を読む処理として、`--add` だけを試している。`--add` では、参照を ID に置き換える処理が先に停止するため、この確認がなくても通る。

### 影響と根拠

- 仕様書（`07.scripts.md` 4.3 節）は「検証は書き込む前に行い、違反があれば、対象と相手のどちらの記録も変えずに終了コード `1` で停止する」とし、AC 15 も同じことを求めている。今の実装は、これを満たしている。
- 後の変更でこの処理が消えても、テストでは気づけない。今の動作には問題がないため、`minor` とした。
- 同じ方法で壊したほかの 9 か所は、テストが検出した。

### 直す案

- **案 1（推奨）**：`test_other_scripts_stop_and_name_the_file` に、`--remove` と `--set-null parent` の場合を加える。同じテストの中の、数行の追加で済む。
- **案 2**：ほかの 3 つについても、テストを加える。検出できる範囲は広がるが、影響が案内の文言などに限られるため、優先度は低い。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 仕様書と AC 15 が求める動作が、後の変更で消えても気づけないため、直す。
  - 案 1 に加えて、案 2 の 3 か所にもテストを加える。どれも小さい追加で済むためである。

## 修正内容

- **修正概要**：指摘の表の 4 か所に、自動テストを加えた。動作は変えていない。
  - 書き込む前の確認：`test_other_scripts_stop_and_name_the_file` に、`--remove`（ID とパス）と `--set-null parent` の場合を加えた。
  - 自己参照と親子の片側だけの記録が重なった場合：`test_self_reference_is_not_taken_for_another_parent`
  - 書かれている値と同じ値の指定：`test_missing_references_stop_only_new_values`
  - 管理ルートの名前に空白がある場合の案内：`test_command_can_be_run_as_shown_under_a_root_with_spaces`
- **確認**：指摘の表にある 4 つの壊し方を写しで再現し、どれも検出することを確かめた。
- **関連コミット**：`fa66866`

## 独立再確認結果

- **結果**：解消（2026-12-29）
- **確認した方法**：
  - 指摘の表の 4 か所に、自動テストが加わったことを照合した。
  - 相手の記録の確認を、消すのではなく、対象を書き込んだ後へ移した。`test_other_scripts_stop_and_name_the_file` が検出した。
  - `listed_by` に自分自身を含める場合と、パスを引用符で囲まない場合も、加えたテストが検出した。
  - 書かれている値と同じ値の指定では、自己参照を拒否する壊し方と、書かれていない誤った値を受け付ける壊し方を、`test_missing_references_stop_only_new_values` が検出した。
  - ほかの指摘のために加えたテストに見つかった抜けは、[implementation-round2-010](implementation-round2-010-tests-miss-late-claude-md-check.md) に登録した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0（対象 `cda7b80`）
- **未確認事項**：Windows での実行
