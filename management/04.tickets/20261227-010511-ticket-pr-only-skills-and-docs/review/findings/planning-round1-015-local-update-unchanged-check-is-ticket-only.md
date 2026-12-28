---
id: planning-round1-015-local-update-unchanged-check-is-ticket-only
title: "`local-update` の手順が変わらないことの検証が、チケットの基本の流れに限られている"
status: done
created: 2026-12-27 12:15:06
updated: 2026-12-27 15:18:43
severity: minor
reviewer: worker-high
---

# `local-update` の手順が変わらないことの検証が、チケットの基本の流れに限られている

## 対象

- `management/04.tickets/20261227-010511-ticket-pr-only-skills-and-docs/plan.md:120-124,132-138`（検証方針）
- `management/04.tickets/20261227-010511-ticket-pr-only-skills-and-docs/index.md:46`（AC 6）
- 比較基点：`2d5abaa (+uncommitted)`

## 指摘内容と根拠

- AC 6 は、`local-update` の手順と案内が変わらないことを、すべての対象スキルとガイドについて求めている。
- 計画の検証は、起票から一覧再生成までの 1 つの流れだけである。議事録・ADR・Runbook・アーカイブ・中止・レビューのスキルも書き換えるが、`local-update` での確認は予定されていない。文書の検査も `pr-only` の記述の有無を見るもので、既存の手順が消えたり変わったりしたことは検出できない。

### 推奨する直し方

- 変更前後の差分を使い、対象スキル 17 件とガイドについて、`local-update` の手順が残っていることを独立レビューの確認項目に加える。
- 文書の検査に、`local-update` で必要な前提条件と一覧再生成のコマンドが残っていることを加える。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：推奨のとおり、対象スキルとガイドの差分確認と、既存の手順が残っていることの検査を加える。

## 修正内容

- **修正概要**：`plan.md` の検証方針に、`local-update` の前提条件とコマンドが残っていることの検査と、対象スキル 17 件とガイドの差分確認を加えた。`local-update` の独立ワーカーの確認には、AC を引き継ぐ場合も加えた。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `plan.md` の検証方針に、`local-update` の前提条件と一覧再生成のコマンドが残っていることの検査と、対象スキル 17 件とガイドの差分確認が加わった。議事録・ADR・Runbook・アーカイブ・中止・レビューのスキルも対象に含まれる。
  - 独立ワーカーの確認には、`local-update` で AC を後続チケットへ引き継ぐ場合も含まれる。AC 6 の例外の範囲と一致する。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：スキルと文書への反映は実装後に確認する。Windows 11 では確認していない。
