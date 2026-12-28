---
id: planning-round1-012-ticket-template-and-readme-not-in-scope
title: チケットのテンプレートと `README.md` が計画の対象から漏れている
status: done
created: 2026-12-27 12:15:06
updated: 2026-12-27 15:18:43
severity: minor
reviewer: worker-high
---

# チケットのテンプレートと `README.md` が計画の対象から漏れている

## 対象

- `management/04.tickets/20261227-010511-ticket-pr-only-skills-and-docs/plan.md:78-97`（6 節・7 節）
- `template/management/templates/ticket-index.md:36`
- `README.md:66-71`
- 比較基点：`2d5abaa (+uncommitted)`

## 指摘内容と根拠

- `ticket-index.md` は、起票直後の「次に取る行動」に「`aico-ticket-start` で作業ブランチを作成する」と書き込む。`pr-only` の 1 PR 完結では、作業ブランチは起票の前に作成済みで、記録に誤った案内が残る。
- `README.md` は、ユーザーガイドの各ページを 1 つずつ一覧にしている。新しいページ `06.pr-only-workflow.md` を加えると、このページだけが一覧から漏れる。

### 推奨する直し方

- `ticket-index.md` は、「DoR を確認し `aico-ticket-start` で着手する」のように、両方の統合ポリシーで正しい文に直す。
- `README.md` のガイド一覧に新しいページを加える。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：推奨のとおり、両方を対象に加える。`README.md` は着手時に合意した範囲の外だが、ガイド一覧への 1 行の追加に限って加える。

## 修正内容

- **修正概要**：`plan.md` 6 節に `ticket-index.md`、7 節に `README.md` を加えた。`index.md` の AC 4・AC 5 と任せる範囲にも反映した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `plan.md` 6 節に `ticket-index.md` の新しい文が、7 節に `README.md` への 1 行の追加がある。`index.md` の AC 4・AC 5 と任せる範囲にも反映され、互いに一致する。
  - 新しい文は、作業ブランチの作成に触れないため、両方の統合ポリシーで正しい。変更前の文に依存するテストやスクリプトは見つからなかった。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：スキルと文書への反映は実装後に確認する。Windows 11 では確認していない。
