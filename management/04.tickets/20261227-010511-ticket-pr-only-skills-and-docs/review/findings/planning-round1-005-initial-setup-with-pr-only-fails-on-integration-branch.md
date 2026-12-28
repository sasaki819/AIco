---
id: planning-round1-005-initial-setup-with-pr-only-fails-on-integration-branch
title: 初回導入で `pr-only` を選ぶと、ガイドの順序どおりでは `init` が失敗する
status: done
created: 2026-12-27 12:15:05
updated: 2026-12-27 15:18:43
severity: major
reviewer: worker-high
---

# 初回導入で `pr-only` を選ぶと、ガイドの順序どおりでは `init` が失敗する

## 対象

- `management/04.tickets/20261227-010511-ticket-pr-only-skills-and-docs/plan.md:93`（7 節の `01.getting-started.md`）
- `docs/04.user-guide/01.getting-started.md:34-58,95-106`
- `README.md:18-24`
- 比較基点：`2d5abaa (+uncommitted)`

## 指摘内容と根拠

- 計画が `01.getting-started.md` の Step 2 に加えるのは、質問一覧とコマンド例だけである。Step 1 の前後でブランチを作る案内は計画にない。
- 模擬リポジトリで、ガイドの順序どおり `main` で `install.py` を実行し、続けて `init.py --integration-policy pr-only` を実行した。`統合ブランチ 'main' 上……での実行は禁止されています` で失敗し、設定は `local-update` のまま残った（終了コード 1）。管理用ブランチへ切り替えると成功した。
- 対話ウィザードも同じブランチガードを通る。保護ブランチの導入先は、質問にすべて答えた後で拒否される。
- Step 4 の初回コミットにも、管理用ブランチから PR / MR で統合する案内が必要になる。

### 推奨する直し方

- 7 節の `01.getting-started.md` の変更内容に、「`pr-only` で始める場合は、導入の前に管理用ブランチを作り、初回コミットを PR / MR で統合する」を加える。
- `README.md` のクイックスタートには、手順を増やさず、ガイドへの短い案内だけを加えるかを検討する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：推奨のとおり、導入の前に管理用ブランチを作る案内をガイドに加える。`README.md` のクイックスタートの手順は変えない（012 で加えるリンクから案内する）。

## 修正内容

- **修正概要**：`plan.md` 7 節の `01.getting-started.md` に、導入の前に管理用ブランチを作り、初回コミットを PR / MR で統合する案内を加えた。新しいページの内容と `index.md` の AC 5 にも加えた。`README.md` のクイックスタートは変えない。
- **検証**：模擬リポジトリ（Linux・Python 3.14.4）で、手順が現在のスクリプトのまま成り立つことを確認した（`notes/001-pr-only-flow-check.md`）。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `plan.md` 7 節の `01.getting-started.md` に、導入の前に管理用ブランチを作ることと、初回コミットを PR / MR で統合することが書かれている。`index.md` の AC 5 にも反映されている。
  - 模擬リポジトリで、`main` から管理用ブランチを作り、`install.py` と対話ウィザード（`pr-only` 以外は既定値）を実行した。統合ブランチは `main` と検出され、統合後まで診断エラーはなかった。
  - 統合ブランチ上で `pr-only` を選ぶと、指摘のとおり拒否された。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：実際の GitHub / GitLab での PR / MR 操作（squash マージで模擬）と Windows 11 での動作。リモート URL からの導入。
