---
id: design-round1-006-rework-after-done-leaves-stale-records
title: 完了後の修正の手順に、変更ファイルと DoD を更新し直す操作がない
status: done
created: 2026-12-27 18:40:00
updated: 2026-12-27 23:40:55
severity: minor
reviewer: worker-high
---

# 完了後の修正の手順に、変更ファイルと DoD を更新し直す操作がない

## 対象

- `docs/03.spec/04.branching.md` 3.2 節「完了後に PR / MR で修正を求められた場合」
- `docs/03.spec/06.skills.md` 3.3 節 `aico-ticket-close`（手順 1 の最後の箇条書き）
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- `done` へ更新した時点の `## 変更ファイル` と DoD は、その後の修正で実物とずれる。模擬リポジトリでは、完了後の修正で新しいファイルを加えても `## 変更ファイル` には載らず、`doctor.py` も検出しなかった。
- `closing / working` へ戻す場合は、指摘の記録、修正、再確認と進む。`aico-review-recheck` は、`closing` で全件の解消を確認すると、そのまま `done` へ更新する。`aico-ticket-close` を通らないため、変更ファイルと DoD を更新し直す機会がない。
- 手順の「完了を確定し直す」だけでは、`aico-review-recheck` での更新で済むのか、`aico-ticket-close` の手順をやり直すのかが、読む人によって変わる。

### 推奨する直し方

- 「完了を確定し直す」を、「`## 変更ファイル` と DoD を更新し、人間の承認を得て `done` へ更新する」のように具体的に書く。再確認の後に、どのスキルで行うかも示す。
- 完了のまま直す場合も、変更したファイルが増減したときは `update_changed_files.py` を実行すると書く。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：変更ファイルと DoD を更新してから完了を確定し直すと書き、担当するスキルも示す。

## 修正内容

- **修正概要**：`docs/03.spec/04.branching.md` 3.2 節を順序のある手順に書き直し、再確認の後に `## 変更ファイル` と DoD を更新してから完了を確定し直すことにした。完了のまま直す場合の変更ファイルの更新も加えた。担当は `aico-ticket-close` とし、`docs/03.spec/06.skills.md` の `aico-ticket-close`・`aico-review-recheck` に反映した。
- **検証**：模擬リポジトリ（Linux・Python 3.14.4）で、書いた手順が現在のスクリプトのまま成り立つことを確認した（`notes/001-pr-only-flow-check.md`）。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `04.branching.md` 3.2 節の手順 3、`06.skills.md` の `aico-ticket-close`（前提条件・手順 1）、`aico-review-recheck` 手順 5 がつながり、再確認の後に `aico-ticket-close` で変更ファイルと DoD を更新する流れになった。完了のまま直す場合の更新も書かれている。
  - 模擬リポジトリで、完了、差し戻し、指摘の記録、修正、再確認、`re-reviewing` のままの更新、完了、統合までを通した。追加したファイルが `## 変更ファイル` に載り、`doctor.py` のエラーはなかった。
  - 再確認以外のスキルから完了へ進む経路には、同じ引き継ぎがない。新しい指摘 `design-round2-002-rework-exit-bypasses-ticket-close` とした。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：実際の GitHub / GitLab での PR / MR 操作（squash マージで模擬）と Windows 11 での動作。
