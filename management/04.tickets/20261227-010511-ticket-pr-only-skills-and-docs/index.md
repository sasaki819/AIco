---
id: 20261227-010511-ticket-pr-only-skills-and-docs
title: スキル・AGENTS.md・関連文書を PR 型運用（pr-only）に対応させる
status: open
created: 2026-12-27 01:05:11
updated: 2026-12-27 01:05:11
phase: drafting
phase_status: working
branch: feature/20261227-010511-ticket-pr-only-skills-and-docs
parent: null
children: []
discussions: [20261223-034408-discussion-protected-branch-and-team-workflow]
adrs: [20261223-050356-adr-pr-only-workflow-and-dashboard-policy]
---

# スキル・AGENTS.md・関連文書を PR 型運用（pr-only）に対応させる

## 概要

先行チケット（Part 1）で追加した統合ポリシー `pr-only` を、実際の運用で使えるようにする。  
Part 1 はスクリプトと基盤仕様だけを対応させた。`AGENTS.md` とスキルは今も統合ブランチでの起票や一覧更新を指示しているため、`pr-only` の導入先で手順どおりに進めると、スクリプトに実行を拒否される。

本チケットでは、`AGENTS.md`・スキル・仕様書・ポリシー文書・ユーザーガイドを両方の統合ポリシーに対応させる。既定の `local-update` の手順は変えない。  
議事録で合意した `v0.6.0` の範囲のうち、PR 型運用モードの「スキルと文書の更新」にあたる。

## AC（受け入れ条件）

- [ ] `template/AGENTS.md` のブランチ責務と一覧の扱いを、統合ポリシー（`local-update`／`pr-only`）別に記述すること（40 行以内を維持すること）。
- [ ] 次の配布スキル 17 件が、両方の統合ポリシーで正しい前提条件・手順・次の案内を示すこと。`pr-only` で拒否される操作（統合ブランチ上での記録作成やマージ後の一覧再生成など）を案内しないこと。
  - チケット：`aico-create-ticket`・`aico-ticket-start`・`aico-ticket-plan`・`aico-ticket-close`・`aico-ticket-cancel`・`aico-ticket-status`・`aico-ticket-pr`
  - レビュー：`aico-review`・`aico-review-fix`・`aico-review-recheck`・`aico-review-triage`（Runbook 実施記録のレビューが、統合ブランチ上での実行を前提にしている）
  - 共有記録・管理：`aico-discuss`・`aico-create-adr`・`aico-create-runbook`・`aico-runbook-run`・`aico-archive`・`aico-doctor`
- [ ] `aico-ticket-plan` に、PR の大きさを確認する観点を加えること。
- [ ] 仕様書（`docs/03.spec/03.workflow.md`・`docs/03.spec/06.skills.md`）と次のポリシー 3 文書から、`pr-only` と矛盾する記述をなくすこと。
  - `docs/02.policy/01.core-concepts.md` 5 章：ブランチの責務と共有ファイルの更新制限を、統合ポリシー別の記述にする。
  - `docs/02.policy/02.glossary-and-overview.md` 5.1 節：用語表へ「統合ポリシー」と「管理用ブランチ」を加える。
  - `docs/02.policy/03.information-management.md` 5 章：`pr-only` では一覧とダッシュボードを静的な案内文に固定することを加える。
- [ ] ユーザーガイド（`docs/04.user-guide/`）と同期先の `template/management/01.manual/`（完全一致）に、次の内容を加えること。
  - 統合ポリシーの選び方と、初期設定ウィザードの質問への追加（`01.getting-started.md` Step 2）
  - `pr-only` での進め方（作業ブランチは統合ブランチから切って短命にする、1 PR で完結させる、「区切って閉じる」）
  - `pr-only` での `update` 手順と、`local-update` との相互の切替手順
  - `pr-only` で参照を片側だけ `--remove` した場合の制約
- [ ] `local-update` の手順と案内が、本チケットの前後で変わらないこと。
- [ ] `pr-only` に設定した模擬リポジトリで、更新後のスキルの手順どおりに起票から完了まで進められることを確認すること。
- [ ] 自動テスト（`tests/test_user_guide.py` ほか）を拡充し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・ポリシー／仕様書／ユーザーガイド（`docs/`）・自動テスト（`tests/`）の調査・設計・更新・検証（AIco 本体ルート直下の運営領域は、次版リリース時の自己適用へ委ねる）。スクリプトの動作は変更しない。変更が必要だとわかった場合は、作業を止めて人間に確認する。
- **未決事項**：次の 3 点は `aico-ticket-plan` で確定する。
  - スキルへの書き方（統合ポリシー別の手順を各スキルに書くか、共通部分を `AGENTS.md` にまとめるか）
  - `pr-only` での `aico-create-ticket` と `aico-ticket-start` の分担（作業ブランチの作成と起票を、どちらのスキルで行うか）
  - ほかの起票済みチケットとの着手順。`20261223-050409-ticket-docs-rebase-index-conflict-guide` と `20261223-050409-ticket-dashboard-html-json-and-pages` は同じユーザーガイドを変更する。また `pr-only` の案内文は、`20261223-050409-ticket-dashboard-html-json-and-pages` で追加するダッシュボードを一覧の代わりの参照先にしている。
- **着手合意**：未合意

## 現在地

- **状況**：起票完了
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：DoR を確認し `aico-ticket-start` で作業ブランチを作成する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

変更されたプロジェクト資産はない。

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：
- **未検証項目と人の判断結果**：なし
- **プロジェクト側設計書・仕様書の更新確認**：未確認（不要時は理由を記載する）
- **ADR の要否判断**：未確認（不要時は理由、作成時は相対リンクを記載する）
- **関連記録への導線確認**：未確認

## 親子チケット・関連

- 議事録：[20261223-034408-discussion-protected-branch-and-team-workflow](../../02.discussions/20261223-034408-discussion-protected-branch-and-team-workflow.md)
- ADR：[20261223-050356-adr-pr-only-workflow-and-dashboard-policy](../../03.adr/20261223-050356-adr-pr-only-workflow-and-dashboard-policy.md)
- 先行チケット（Part 1：スクリプトと基盤仕様）：[20261223-050409-ticket-pr-only-workflow-mode](../20261223-050409-ticket-pr-only-workflow-mode/index.md)（対象範囲の合意内容は [plan.md](../20261223-050409-ticket-pr-only-workflow-mode/plan.md) §1）
- 関連チケット（既存不具合の修正）：[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md)
- 関連チケット（ユーザーガイドを変更）：[20261223-050409-ticket-docs-rebase-index-conflict-guide](../20261223-050409-ticket-docs-rebase-index-conflict-guide/index.md)
- 関連チケット（ダッシュボード）：[20261223-050409-ticket-dashboard-html-json-and-pages](../20261223-050409-ticket-dashboard-html-json-and-pages/index.md)
