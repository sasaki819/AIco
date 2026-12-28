---
id: planning-round1-006-agents-md-section3-conflicts-with-policy-lookup
title: "`AGENTS.md` 3 節の「マニフェストと一覧を参照する条件」が、置換後の規約と食い違う"
status: done
created: 2026-12-27 12:15:05
updated: 2026-12-27 15:18:43
severity: major
reviewer: worker-high
---

# `AGENTS.md` 3 節の「マニフェストと一覧を参照する条件」が、置換後の規約と食い違う

## 対象

- `management/04.tickets/20261227-010511-ticket-pr-only-skills-and-docs/plan.md:16-23,83`（2 節・6 節）
- `template/AGENTS.md:27`
- `docs/03.spec/05.agent-config.md:40`
- 比較基点：`2d5abaa (+uncommitted)`

## 指摘内容と根拠

- 計画は、`AGENTS.md` の「管理ルートとブランチ責務」の 1 項目だけを置き換える。
- 置換文案は、更新するブランチを `management/aico-manifest.json` の `integration_policy` で決めるとしている。しかし 3 節には、このファイルは「チケット外作業や全体把握が必要な場合のみ参照する」とあり、そのまま残る。次の工程が明確なときは `aico-ticket-status` を通らずにスキルを直接実行できるため、チケット作業中に統合ポリシーを確認しないまま進むおそれがある。
- 3 節は、全体把握に `management/index.md` を参照するとも案内している。`pr-only` では固定の案内文しかなく、置換文案の「記録の原本と PR / MR 一覧で確認する」と食い違う。
- `05.agent-config.md` 2.1 節の記載項目 3 にも同じ条件がある。計画が挙げるのは「統合ポリシー別のブランチ責務」だけで、この項目には触れていない。
- 置換文案そのものは、30 行が 33 行になるだけで 40 行以内に収まる。既存テストの必須語句・Markdown 構造・マーカーにも問題はない。

### 推奨する直し方

- `AGENTS.md` 3 節の該当文を、「統合ポリシーはマニフェストまたはスクリプトの出力で確認する」「`management/index.md` による全体把握は `local-update` の場合だけ」と読めるように直す。
- `05.agent-config.md` 2.1 節は、項目 1 と項目 3 の両方を対象にする。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：推奨のとおり、`AGENTS.md` 3 節と `05.agent-config.md` 2.1 節の項目 3 も直す。

## 修正内容

- **修正概要**：`plan.md` 2 節の置換対象を 2 か所にし、`AGENTS.md` 3 節の括弧書きの文案を加えた。6 節の `05.agent-config.md` は、記載項目 1 と 3 の両方を対象にした。2 か所を置き換えても 33 行で、`tests/test_user_guide.py` の 11 件が通ることを、別の作業ツリーで確認した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - 置換文案 2 か所を `git archive HEAD` の写しの `template/AGENTS.md` に当てた。30 行が 33 行になり、40 行以内に収まる。
  - 写しで `tests/test_user_guide.py` の 11 件と、全自動テスト 157 件が通過した。
  - 3 節の文案は、統合ポリシーの確認にマニフェストを使うことと、`management/index.md` を `local-update` に限ることを示しており、1 節の文案と食い違わない。`05.agent-config.md` 2.1 節の項目 1 と 3 も対象に入っている。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：スキルと文書への反映は実装後に確認する。Windows 11 では確認していない。
