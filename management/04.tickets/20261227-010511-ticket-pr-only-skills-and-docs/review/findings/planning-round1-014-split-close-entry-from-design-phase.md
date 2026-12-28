---
id: planning-round1-014-split-close-entry-from-design-phase
title: 途中で区切って閉じる手順に、クロージングへ進むまでの操作がない
status: done
created: 2026-12-27 12:15:06
updated: 2026-12-27 15:18:43
severity: minor
reviewer: worker-high
---

# 途中で区切って閉じる手順に、クロージングへ進むまでの操作がない

## 対象

- `management/04.tickets/20261227-010511-ticket-pr-only-skills-and-docs/plan.md:54-58`（4 節の「途中で区切って閉じる場合」）
- `template/management/scripts/_lib/validation.py:513-516`
- `template/.agents/skills/aico-ticket-close/SKILL.md:20`
- 比較基点：`2d5abaa (+uncommitted)`

## 指摘内容と根拠

- 計画の手順は `aico-ticket-close` の中に置かれる。このスキルの前提条件は、`closing / working` で、未解決の指摘が 0 件であることである。
- 中断やスコープ過大は、設計や実装の途中で起きる。模擬リポジトリでは、`design / working` から `closing / working` への更新は「通常遷移外」として拒否された。`implementation / working` を経由すると成功した。レビュー指摘が残っている場合の扱いも書かれていない。
- 手順の先頭にこの操作がないと、途中で区切ろうとした利用者が前提条件で止まる。

### 推奨する直し方

- 手順の先頭に、`closing / working` へ進む操作を加える。設計中の場合は `implementation / working` を経由する。
- 未解決の指摘は、修正するか、人間が見送りを決めてから進めることを書く。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：推奨のとおり、手順の先頭に、クロージングへ進むまでの操作と未解決の指摘の扱いを加える。

## 修正内容

- **修正概要**：`plan.md` 4.2 節の区切って閉じる手順に、未解決の指摘を 0 件にすることと、`closing / working` へ進む操作（設計中の場合は `implementation / working` を経由）を加えた。
- **検証**：模擬リポジトリ（Linux・Python 3.14.4）で、手順が現在のスクリプトのまま成り立つことを確認した（`notes/001-pr-only-flow-check.md`）。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `plan.md` 4.2 節の手順 4 と 5 に、未解決の指摘を 0 件にすることと、設計中の場合に `implementation / working` を経由することが書かれている。5 節では `aico-ticket-close` の前提条件も変更箇所に入っている。
  - 模擬リポジトリで、設計レビューの指摘が 2 件残った状態から始めた。1 件を見送り、1 件を修正し、`implementation / working` を経由して完了と統合まで進められた。`--force` は不要だった。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：実際の GitHub / GitLab での PR / MR 操作（squash マージで模擬）と Windows 11 での動作。
