---
id: design-round2-001-split-close-from-closing-review-loop
title: クロージング中のレビュー対応から区切って閉じると、手順 4 の状態更新で止まる
status: done
created: 2026-12-27 23:40:54
updated: 2026-12-28 00:02:29
severity: minor
reviewer: worker-high
---

# クロージング中のレビュー対応から区切って閉じると、手順 4 の状態更新で止まる

## 対象

- `docs/03.spec/04.branching.md` 3.3 節の手順 4
- `docs/03.spec/06.skills.md` 3.3 節 `aico-ticket-close`（前提条件の作業ブランチ側）
- `plan.md` 4.2 節「途中で区切って閉じる場合」の手順 5
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- 手順 4 は、どの状態からも `closing / working` へ進めるとし、`fixing` の場合は先に `re-reviewing` へ更新するとしている。しかし、すでに `closing` フェーズにいる場合、`reviewing`・`triaging`・`re-reviewing` から `working` へは戻せない。
- `pr-only` では、完了後に PR / MR で修正を求められると `closing / fixing` で直す。そこで残りを後続チケットへ分ける場合に、この状態から区切ることになる。
- 模擬リポジトリで `closing / fixing` から手順どおりに進めると、`re-reviewing` への更新は成功し、`closing / working` への更新が「同一フェーズ内での通常遷移外です」で終了した。`pr-only` と `local-update` のどちらでも同じ結果になった。エラーは `--force` を案内する。
- `working` へ戻さず、`re-reviewing` のまま完了へ更新すると、どちらの統合ポリシーでも成功した。ただし、`aico-ticket-close` の前提条件が `re-reviewing` を認めるのは、`pr-only` で完了後の修正を終えた場合だけである。区切って閉じる場合に使ってよいかは読み取れない。
- 計画・設計・実装フェーズから始める場合は、現在の手順で問題なく進める。

### 推奨する直し方

- 手順 4 に、「すでに `closing` の場合は `working` へ戻さず、そのまま次の手順へ進む（`fixing` の場合だけ、先に `re-reviewing` へ更新する）」と加える。
- `aico-ticket-close` の前提条件に、途中で区切って閉じる場合は、この手順で許される状態から実行してよいことを加える。

## 採否判断（人間選別）

- **判断**：採用（2026-12-27）
- **理由**：手順どおりに進めると状態の更新で止まり、`--force` を使うことになる。すでに `closing` の場合は、`working` へ戻さず次の手順へ進む形に直す。

## 修正内容

- **`docs/03.spec/04.branching.md` 3.3 節の手順 4**：フェーズ別に分けた。`closing` より前なら `closing / working` へ進め、すでに `closing` なら `phase_status` を変えずに次の手順へ進む。どちらの場合も、`fixing` からは先に `re-reviewing` へ更新する。
- **`docs/03.spec/06.skills.md`**：2.1 節の表と 3.3 節の `aico-ticket-close` の前提条件に、途中で区切って閉じる場合はどのフェーズからでも開始してよいことを加えた。未解決の指摘の解消と `closing` への更新は、手順の中で行う。
- **`plan.md`**：4.2 節の「途中で区切って閉じる場合」の手順 5 と、検証方針の自動テストに反映した。
- **確認**：模擬リポジトリで、`closing` の 5 つの状態から新しい手順どおりに区切って閉じた。どちらの統合ポリシーでも、`--force` を使わずに完了・統合・`doctor.py` の診断まで成功した。
- **関連コミット**：未コミット（作業ブランチの作業ツリー）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `04.branching.md` 3.3 節の手順 4 は、`closing` より前と、すでに `closing` の場合に分かれている。後者は `phase_status` を変えずに次へ進むため、`working` への更新で止まらない。`fixing` から先に `re-reviewing` へ更新する規則は、どちらの場合にもかかる。
  - `06.skills.md` 2.1 節の表と 3.3 節の `aico-ticket-close` の前提条件は、途中で区切って閉じる場合に、どのフェーズからでも開始できるとしている。`plan.md` 4.2 節の手順 5 とも一致する。
  - 自分で書いた模擬スクリプトで、起票から通常の遷移だけで `closing` へ進め、5 つの状態から見送りで区切る場合と、`triaging`・`fixing` から修正して区切る場合を実行した。どちらの統合ポリシーでも、`--force` を使わずに完了・統合まで進み、`doctor.py` の診断も通った。
  - `pr-only` の完了後の修正中（`closing / fixing`）から区切る場合も成功した。`--force` を使ったのは、`04.branching.md` 3.2 節の手順 1 で定めた再開時だけである。
  - 手順を変えていない `implementation / fixing` と `design / triaging` からの区切りも、これまでどおり成功した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：Windows 11 での動作と、実際の GitHub / GitLab での PR / MR 操作。配布スキルとガイドへの反映は次の工程のため対象外とした。
