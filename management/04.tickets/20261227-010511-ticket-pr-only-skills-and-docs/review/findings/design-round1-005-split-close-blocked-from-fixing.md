---
id: design-round1-005-split-close-blocked-from-fixing
title: 区切って閉じる手順が、指摘の修正中（`fixing`）から始めると状態の更新で止まる
status: done
created: 2026-12-27 18:40:00
updated: 2026-12-27 23:40:55
severity: minor
reviewer: worker-high
---

# 区切って閉じる手順が、指摘の修正中（`fixing`）から始めると状態の更新で止まる

## 対象

- `docs/03.spec/04.branching.md` 3.3 節の手順 3・4
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- 手順 3 は、未解決の指摘を「修正するか、人間が見送りを決めて 0 件にする」とし、手順 4 で `closing / working` へ進める。直接進めない場合として挙げているのは、設計中（`design`）だけである。
- 採用済みの指摘を修正している途中（`fixing`）に、残りを見送って区切る場合も直接進めない。模擬リポジトリでは、`implementation / fixing` で指摘を見送りにした後、`closing / working` への更新が「フェーズ間の通常遷移外です」で終了した。`re-reviewing` を経由すると成功した。
- `validate_transition()`（`template/management/scripts/_lib/validation.py`）は、次のフェーズへ進める状態を `working`・`reviewing`・`triaging`・`re-reviewing` に限っている。設計中の `fixing` から `implementation / working` へ進む場合も同じである。
- エラーは `--force` を案内するため、利用者や AI が不要な強制更新を選びやすい。

### 推奨する直し方

- 手順 4 に、`fixing` の場合は `re-reviewing` を経由することを加える。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：推奨する直し方のとおり、`fixing` の場合は `re-reviewing` を経由すると書く。

## 修正内容

- **修正概要**：`docs/03.spec/04.branching.md` 3.3 節の手順 4 に、指摘の修正中（`fixing`）の場合は先に `re-reviewing` へ更新することを加えた。
- **検証**：模擬リポジトリ（Linux・Python 3.14.4）で、書いた手順が現在のスクリプトのまま成り立つことを確認した（`notes/001-pr-only-flow-check.md`）。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `04.branching.md` 3.3 節の手順 4 と `plan.md` 4.2 節に、`fixing` の場合は先に `re-reviewing` へ更新することが加わった。
  - 模擬リポジトリで、計画・設計・実装の各フェーズについて、`working`・`reviewing`・`triaging`・`fixing`・`re-reviewing` の 15 通りから手順 4 のとおりに進めた。すべて `--force` なしで `closing / working` へ進み、完了できた。指摘にあった `implementation / fixing` も含む。
  - クロージング中のレビュー状態から始める場合は、別の制約で止まる。本指摘の対象（次のフェーズへ進む操作）とは異なるため、新しい指摘 `design-round2-001-split-close-from-closing-review-loop` とした。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：実際の GitHub / GitLab での PR / MR 操作（squash マージで模擬）と Windows 11 での動作。
