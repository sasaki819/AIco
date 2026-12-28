---
id: 20261223-050409-ticket-docs-rebase-index-conflict-guide
title: 直接コミット型での rebase 一覧競合解消手順と本体 AGENTS.md 方針を追記する
status: open
created: 2026-12-23 05:04:09
updated: 2026-12-29 03:30:02
phase: drafting
phase_status: working
branch: feature/20261223-050409-ticket-docs-rebase-index-conflict-guide
parent: null
children: []
discussions:
  - 20261223-034408-discussion-protected-branch-and-team-workflow
  - 20261205-204527-discussion-git-rebase-and-index-conflict-handling
adrs:
  - 20261223-050356-adr-pr-only-workflow-and-dashboard-policy
---

# 直接コミット型での rebase 一覧競合解消手順と本体 AGENTS.md 方針を追記する

## 概要

直接コミット型運用で `git rebase` や `git merge` を実行した際に発生する自動生成一覧（`index.md`）の競合解消手順（`rebuild_indexes.py --allow-non-integration` の実行）をユーザーガイドへ追記する。  
あわせて、AIco 本体リポジトリの `AGENTS.md` マーカー外へ `--rebase-merges` を用いる統合方針を記載する。

## AC（受け入れ条件）

- [ ] `docs/04.user-guide/`（該当章・トラブルシューティング）および同期先の `template/management/01.manual/`（完全一致）へ、直接コミット型での rebase / merge 時に一覧ファイルが競合した場合の再生成手順（`rebuild_indexes.py --allow-non-integration` の使用、および競合が頻発するチーム向けには PR 型運用モードを選択できる旨の案内）を追記すること。
- [ ] AIco 本体リポジトリのルート `AGENTS.md` マーカー外（「AIco 本体開発の補足規約」）へ、並列作業で分岐した際に `--rebase-merges` を用いる方針を記載すること（AIco 管理マーカー内は変更しないこと）。
- [ ] `diff -ru docs/04.user-guide template/management/01.manual` の差分ゼロ、自動テスト全件通過、および `tools/aico doctor --strict` 通過を確認すること。

## DoR（着手合意）

- **任せる範囲**：`docs/04.user-guide/`・`template/management/01.manual/`・本体 `AGENTS.md`（マーカー外）の更新と検証（独立チケットのため他チケットに依存せず着手可能）。
- **未決事項**：次の 2 点は `aico-ticket-plan` で確定する。
  - ユーザーガイド内の追記先章の配置（FAQ／トラブルシューティング等）
  - 統合ブランチを rebase する場合の注意の書き方。未 push のコミットを含む作業ブランチを付け替えないと、統合時にチケットの記録が競合する。[関連チケット](../20261227-010511-ticket-pr-only-skills-and-docs/index.md) では、`04.user-guide.md` 5 章で merge を勧めたため、`--rebase-merges` を用いる方針と食い違わないようにする。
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

- 議事録（主）：[20261223-034408-discussion-protected-branch-and-team-workflow](../../02.discussions/20261223-034408-discussion-protected-branch-and-team-workflow.md)
- 議事録（引き継ぎ元）：[20261205-204527-discussion-git-rebase-and-index-conflict-handling](../../02.discussions/20261205-204527-discussion-git-rebase-and-index-conflict-handling.md)
- ADR：[20261223-050356-adr-pr-only-workflow-and-dashboard-policy](../../03.adr/20261223-050356-adr-pr-only-workflow-and-dashboard-policy.md)
- 関連チケット（同じガイドを変更）：[20261227-010511-ticket-pr-only-skills-and-docs](../20261227-010511-ticket-pr-only-skills-and-docs/index.md)
