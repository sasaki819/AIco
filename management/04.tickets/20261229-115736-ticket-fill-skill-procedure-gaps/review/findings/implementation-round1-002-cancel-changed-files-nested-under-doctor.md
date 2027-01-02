---
id: implementation-round1-002-cancel-changed-files-nested-under-doctor
title: "aico-ticket-cancel（#6）の ## 変更ファイル 更新が doctor.py 修復項目配下に置かれている"
status: done
created: 2027-01-01 23:27:55
updated: 2027-01-02 01:45:54
severity: major
reviewer: worker-high
---

# aico-ticket-cancel（#6）の ## 変更ファイル 更新が doctor.py 修復項目配下に置かれている

## 対象

- **対象ファイル**：`template/.agents/skills/aico-ticket-cancel/SKILL.md:68-73`
- **比較基点**：`1eac0d5 (+uncommitted)`

## 指摘内容と根拠

`template/.agents/skills/aico-ticket-cancel/SKILL.md:72` で追加した `## 変更ファイル` の更新項目が、`1. doctor.py で、リンク切れと、片側だけの相互参照がないことを確かめる。あれば、次のとおり直す。` の 4 番目の子箇条書きとして配置されている。

- チケット [index.md](../../index.md) の `#6` および `doctor.py` の実仕様どおり、残さなかった成果物が `## 変更ファイル` に残っていても `doctor.py` は検出しない。
- 「あれば、次のとおり直す。」の配下に並べると、`doctor.py` がエラーを出したときだけ行う修復手順と誤読され、`## 変更ファイル` の更新漏れにつながる。
- 一方、`docs/03.spec/06.skills.md:465` では `doctor.py` の子箇条書きから外れた独立項目として配置されており、配布原本と仕様書の構造も食い違っている。

| 根拠箇所 | 確認した事実 |
| :--- | :--- |
| `template/.agents/skills/aico-ticket-cancel/SKILL.md:68-72` | `1. doctor.py ... あれば、次のとおり直す。` の子箇条書き 4 番目に `## 変更ファイル` の更新が配置されている |
| `docs/03.spec/06.skills.md:461-465` | `doctor.py` の確認結果による修復 3 項目とは別の独立箇条書きとして配置されている |
| `tests/test_user_guide.py:1825-1829` | `test_step_numbers_point_to_the_intended_steps` は「手順 2」が `rebuild_indexes.py` であることを固定している |

**推奨修正**：

- `1.` と `2.` の番号は変えず、`template/.agents/skills/aico-ticket-cancel/SKILL.md:72` を「あれば、次のとおり直す。」の子箇条書きから外した独立段落（または `1.` の確認事項とは別の独立注記・行）へ移し、`doctor.py` の検出結果にかかわらず成果物を残さず記録のみ取り込んでコミットした場合に実行する旨を明記する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-02）
- **理由**：`#6` の `## 変更ファイル` 更新を `doctor.py` 修復項目配下から独立させ、`doctor.py` の検出有無にかかわらず実行すべき手順であることを明確化するため。

## 修正内容

- **変更対象**：`template/.agents/skills/aico-ticket-cancel/SKILL.md`、`docs/03.spec/06.skills.md`、`tests/test_user_guide.py`
- **修正概要**：`## 変更ファイル` 更新の記述を `1. doctor.py ...` の子箇条書き（修復 3 項目の配下）から外し、`1.` と `2.` の手順番号を維持したまま独立段落として配置した。
- **条件の明記と検査同期**：`doctor.py` の検出有無にかかわらず成果物を残さず記録のみ取り込んでコミットした場合に実行する旨を `aico-ticket-cancel/SKILL.md` および `06.skills.md` へ明記し、`test_user_guide.py` の `SHARED_RULES` と `#6` 検査を同期更新した。
- **コミット状態**：作業ブランチ未コミット（独立再確認後にコミット予定）。

## 独立再確認結果

- **判定**：解消（`status: done`・2027-01-02）
- **確認内容**：
  - `template/.agents/skills/aico-ticket-cancel/SKILL.md:66-74` で、`## 変更ファイル` 更新の記述が `1. doctor.py ...` の修復 3 項目配下から外され、`1.` と `2.` の番号を維持した独立段落として配置されていることを確認した。
  - `aico-ticket-cancel/SKILL.md:70` および `docs/03.spec/06.skills.md:465` の双方で、`doctor.py` の検出有無にかかわらず成果物を残さず記録のみ取り込んでコミットした場合に実行する旨が整合していることを確認した。
  - `python3 -m unittest tests/test_user_guide.py -v`（31 件）がすべて通過し、`test_step_numbers_point_to_the_intended_steps` および `test_procedure_gap_guidance_is_stated` の `#6` 検査（独立行確認を含む）が通ることを確認した。
- **実行環境**：Linux / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）での検証・全件テストスイート再実行（親側で並列実施中）
