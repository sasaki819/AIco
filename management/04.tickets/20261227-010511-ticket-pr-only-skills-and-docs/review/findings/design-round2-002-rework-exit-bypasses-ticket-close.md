---
id: design-round2-002-rework-exit-bypasses-ticket-close
title: 完了後の修正が、再確認以外の経路では変更ファイルと DoD を更新しないまま完了する
status: done
created: 2026-12-27 23:40:54
updated: 2026-12-28 00:02:29
severity: minor
reviewer: worker-high
---

# 完了後の修正が、再確認以外の経路では変更ファイルと DoD を更新しないまま完了する

## 対象

- `docs/03.spec/06.skills.md` 3.4 節 `aico-review`（手順 1 の最後の箇条書き）・`aico-review-triage`（手順 4）、3.3 節 `aico-ticket-close`（前提条件）
- 照合先：`docs/03.spec/04.branching.md` 3.2 節「完了後に PR / MR で修正を求められた場合」の手順 3
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- `pr-only` の完了後の修正で、`done` へ更新せず `aico-ticket-close` へ引き継ぐ規定は、`aico-review-recheck` にしかない。次の 2 つの経路では、別のスキルが `closing` から直接 `done` へ更新する。
  - 再確認で新しい指摘が見つかり、人間がすべて見送った場合：`aico-review-triage` が `done` へ更新する。
  - 再確認の後に追加ラウンドのレビューを行い、指摘が 0 件だった場合：`aico-review` が `done` へ更新する。
- どちらも修正を終えた後の経路なので、`## 変更ファイル` と DoD が古いまま完了する。`04.branching.md` 3.2 節の手順 3（更新してから完了を確定し直す）とも食い違う。
- 模擬リポジトリで両方の経路を実行すると、`done` への更新は成功し、修正で追加したファイルは `## 変更ファイル` に載らなかった。`doctor.py` も検出しなかった。
- `aico-ticket-close` の前提条件が認めるのは `re-reviewing` だけのため、`triaging` や `reviewing` で終わった場合は、引き継ぎ先でも前提条件に合わない。この 2 つの状態からは `closing / working` へも戻せない。

### 推奨する直し方

- `aico-review` と `aico-review-triage` にも、`pr-only` の完了後の修正では `done` へ更新せず、`aico-ticket-close` で完了を確定し直すと書く。
- `aico-ticket-close` の前提条件を、完了後の修正では `reviewing`・`triaging`・`re-reviewing` のいずれからでも実行してよい（未解決の指摘が 0 件であること）と直す。スクリプトは、いずれの状態からも `done` への更新を認めている。

## 採否判断（人間選別）

- **判断**：採用（2026-12-27）。`pr-only` の完了後の修正だけでなく、`local-update` も含めて直す。
- **理由**：同じ記録漏れは、どちらの統合ポリシーでも、クロージング中にレビューした場合に起きる（`notes/001-pr-only-flow-check.md`）。クロージング中のレビューを終えた後は、レビューのスキルで直接完了せず、`aico-ticket-close` で変更ファイルと DoD を更新してから完了を確定する。
- **AC の変更**：`local-update` の手順が変わるため、`index.md` の AC 6 の例外に加える。

## 修正内容

- **規則**：クロージング中のレビューを終えた後は、`phase_status` を変えずに `aico-ticket-close` へ引き継ぎ、変更ファイルと DoD を更新してから完了を確定する。両方の統合ポリシーに共通とする。
- **`docs/03.spec/03.workflow.md`**：1.3 節に規則を加え、状態遷移の図の文言を合わせた。2.3 節の手順 4 から 1.3 節を参照する。
- **`docs/03.spec/04.branching.md` 3.2 節**：完了後の修正の手順 3 を、再確認で終わる場合に限らない書き方へ直した。
- **`docs/03.spec/06.skills.md`**：
  - 3.4 節の `aico-review`・`aico-review-triage`・`aico-review-recheck` の手順と状態更新、2.1 節の表を、直接 `done` にせず `aico-ticket-close` へ引き継ぐ形に直した。
  - 3.3 節の `aico-ticket-close` の前提条件に、`reviewing`・`triaging`・`re-reviewing` のまま実行する場合を加えた。手順には、レビューを終えた後に最初からやり直すことを加えた。
  - 2.2 節に、クロージング中のレビューを終えたチケットの推奨次スキルの読み替えを加えた。スクリプトは、完了を確定するまでレビューのスキルを返すためである。
- **`plan.md`・`index.md`**：1 節・4〜6 節・検証方針・判断ログと、AC 6 の例外に反映した。
- **確認**：模擬リポジトリで、再確認で全件解消・全件見送り・追加レビューで指摘 0 件の 3 経路を、どちらの統合ポリシーでも実行した。`aico-ticket-close` の手順を経由すると、修正で増えたファイルが `## 変更ファイル` に載る。
- **関連コミット**：未コミット（作業ブランチの作業ツリー）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `06.skills.md` 3.4 節の `aico-review`・`aico-review-triage`・`aico-review-recheck` は、手順・状態更新・2.1 節の表のすべてで、`closing` の場合は状態を変えずに `aico-ticket-close` へ引き継ぐとしている。直接 `done` にする記述は残っていない。
  - 引き継ぎ先の `aico-ticket-close` は、前提条件で `reviewing`・`triaging`・`re-reviewing` を認め、手順を最初からやり直して変更ファイルと DoD を更新する。`03.workflow.md` 1.3 節・2.3 節、`04.branching.md` 3.2 節の手順 3、`plan.md` 4.2 節、`index.md` の AC 6 とも一致する。
  - 自分で書いた模擬スクリプトで、再確認で全件解消・全件見送り・追加レビューで指摘 0 件の 3 経路と、初回の AI レビューで指摘 0 件の場合を実行した。どちらの統合ポリシーでも、修正で増えたファイルが `## 変更ファイル` に載り、`--force` を使わずに完了・統合・`doctor.py` の診断まで通った。
  - `pr-only` の完了後の修正も、3 経路すべてで同じ結果になった。`--force` を使ったのは、`04.branching.md` 3.2 節の手順 1 で定めた再開時だけである。
  - `closing` 以外のフェーズと Runbook 実施記録のレビューの手順は、`2d5abaa` との差分で、意味が変わっていないことを確認した（Runbook 実施記録の実行ブランチに `pr-only` の場合が加わった点を除く）。
  - レビューを終えた直後にセッションを切り替えた場合の再開条件には不足があるため、新しい指摘 `design-round3-001` とした。記録漏れの解消には影響しない。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：Windows 11 での動作と、実際の GitHub / GitLab での PR / MR 操作。配布スキルとガイドへの反映は次の工程のため対象外とした。
