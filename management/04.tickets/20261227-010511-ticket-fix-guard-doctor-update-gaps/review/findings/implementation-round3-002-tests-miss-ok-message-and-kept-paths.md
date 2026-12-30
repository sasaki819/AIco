---
id: implementation-round3-002-tests-miss-ok-message-and-kept-paths
title: 読み込めない SKILL.md があるのに「正常」とも表示するなど、今回直した箇所の 4 通りの壊し方を自動テストが検出しない
status: done
created: 2026-12-30 00:21:40
updated: 2026-12-30 14:31:33
severity: minor
reviewer: worker-high
---

# 読み込めない SKILL.md があるのに「正常」とも表示するなど、今回直した箇所の 4 通りの壊し方を自動テストが検出しない

## 対象

- `tests/test_daily_scripts.py`：4289〜4298 行（`_check_paths()` の `other items of a record with a path`）、4312 行（`test_missing_references_stop_only_new_values`）、5300〜5303 行（`_ok_messages()`）、5305 行（`test_each_kind_of_file_is_named_and_the_rest_is_still_checked`）
- 比較基点：`2ff4a9f`

## 指摘内容と根拠

今回直した箇所を、写しで 31 通りに壊し、対応するテストを実行した。  
24 通りは検出した。検出しなかった 7 通りのうち、次の 4 通りは、承認された方針か仕様書の記述に反する動作になる。  
残りの 3 通りは、影響が小さいか、まれな書き方だけに影響するため除く。

| 壊した内容 | 実際の影響（写しで確認） |
| :--- | :--- |
| `doctor.py` で、下位の `SKILL.md` を読み込めなくても `cat4_issue` を立てない | `ERROR` と同時に「スキル・ワーカー同期および SKILL.md 規約は正常です」とも表示する。009 で問題にした表示が、一部戻る |
| `doctor.py` で、1 段下の `SKILL.md` だけを確かめる（`rglob` を `glob("*/SKILL.md")` にする） | 2 段以上深い `SKILL.md` では、009 の問題がそのまま戻る（終了コード `0`・「正常です」） |
| `update_frontmatter.py` で、変えない配列の項目のパスも ID に直す | `--set title=…` だけでほかの項目が書き直され、相手の記録も変わる |
| `to_ids()` で、参照先の種別を限らない | `adrs` に議事録のパスが書かれていると、別の ADR を加える更新が「参照先 (adr) が存在しません」で止まる |

### 影響と根拠

- 今の実装は、4 通りのどれも正しく動く。後の変更で壊れても気づけないことが問題のため、`minor` とした。
- **今回の差分が原因**：どれも、今回の差分で加えた処理と、そのテストについての不足である。
- 1 つ目は、`_ok_messages()` がカテゴリ 5〜7 だけを比べ、カテゴリ 4（スキル・ワーカー同期）の「正常」の表示を確かめないためである。直下の `SKILL.md` とワーカーのテンプレートにも、同じ不足がある（こちらは、今回の差分より前からのもの）。
- 3 つ目は、`plan.md` の判断ログの「変えない項目は、10 の決まりのとおり書き直さない」と、`07.scripts.md` 2.3 節の「変わらない項目」に反する。
- 4 つ目は、`07.scripts.md` 4.3 節の「記録を特定できないパスは、書かれている値のまま扱う」に関わる。

### 直す案

- **案 1（推奨）**：既存のテストに、4 つの確認を加える。写しで試し、4 通りとも検出することと、今の実装では通ることを確かめた。
  - カテゴリ 4 に `ERROR` か `WARN` がある場合だけ、「正常」が表示されないことを確かめる。
  - 確認に使う下位の `SKILL.md` を、2 段下に置く。
  - 題名だけを変えた後も、`discussions` のパスがそのまま残ることを確かめる。
  - `followups` に ADR のパスが書かれていても、別の参照を加えられ、パスが残ることを確かめる。
  - 弱点は、テストの行がさらに増えることである。模擬リポジトリは増えないため、時間はほとんど変わらない。
- **案 2**：見送る。今の動作に誤りはないが、009 の問題が戻っても気づけない。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-30、人間が承認）
- **理由・方針**：
  - `implementation-round2-009` で直した問題が戻っても気づけないため、直す。
  - 案 1 を採る。既存のテストに、4 つの確認を加える。

## 修正内容

- **修正概要**：既存のテストに、次の確認を加えた。
  - 「スキル・ワーカー同期」に `ERROR` か `WARN` がある場合は、「正常」が表示されないこと。
  - 2 段下のフォルダにある `SKILL.md` も、診断が示すこと。
  - 題名だけを変えた後と、親だけを外した後に、`discussions` のパスがそのまま残ること。
  - `followups` に ADR のパスが書かれていても、別の参照を加えられ、そのパスが残ること。
- **確認**：指摘の 4 通りに壊すと、すべてテストが検出した。以前からあった、直下の `SKILL.md` とワーカーのテンプレートの不足も、壊すと検出する。
- **関連コミット**：`81c9501`

## 独立再確認結果

- **判定**：解消（`done`・比較基点 `0e79007`・対象 `a7cacf2`／修正 `81c9501`）
- **確認内容**：
  - `tests/test_daily_scripts.py` の差分を確認し、`_ok_messages()` への `CAT4` 追加、`nested_skill` の 2 段化（`.agents/skills/own-skill/sub/deep/SKILL.md`）、`--set title=改題` と `--set-null parent` 後の `discussions` パス残存確認、`followups` に ADR パスを残したまま別参照を追加する確認がすべて実装されていることを実物で確認した。
  - `/tmp` 配下の独立コピーで指摘の 4 通りすべてを破壊して該当テストを実行し、全件で検出（終了コード `1`）することを確認した。
    - `doctor.py` で本文以外の `SKILL.md` 読込エラー時に `cat4_issue = True` を立てない：`test_each_kind_of_file_is_named_and_the_rest_is_still_checked`（`key='nested_skill', how='encoding'`）が `OK4` の誤出力を検出した。
    - `doctor.py` で 1 段下（`len(md.relative_to(skills_root).parts) > 3` を除外）だけを検査する：同テストが `deep/SKILL.md` の検出漏れを検出した。
    - `update_frontmatter.py` で変えない配列項目のパスも `to_ids()` で ID 化する：`test_paths_are_recorded_as_ids`（`--set title=改題`）が `discussions` パスの消失を検出した。
    - `to_ids()` で `allowed_kinds=None` にして種別を限らない：`test_missing_references_stop_only_new_values` が `followups` 内 ADR パスの ID 化を検出した。
  - 付記の 2 通り（直下 `SKILL.md` のエンコーディングエラー・ワーカー定義テンプレートの構文エラーで `cat4_issue = True` を立てない）も、同テストが検出することを確認した。
  - `python3 -m unittest tests.test_daily_scripts tests.test_lib -v` で 181 件中 180 件通過（失敗 1 件はシェルの `GIT_EDITOR=false` 起因の別テストで、`env -u GIT_EDITOR` で通過を確認）。
- **実行環境**：Linux 7.0.0-56-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0
- **未確認事項**：Windows 11 での動作、他テストファイル（`test_lifecycle`・`test_installer` 等）。
