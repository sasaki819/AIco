---
name: aico-ticket-start
description: DoR（着手合意）を確定し、作業ブランチを作成・切替してチケット対応を開始する。
---

# aico-ticket-start

## 目的

DoR（着手合意）を人間と確定し、作業ブランチを準備してチケットを `in-progress` / `planning` / `working` へ進める。

## 入力

* 対象チケット ID（省略可）

## 前提条件

* 対象チケットの状態が `status: open`・`phase: drafting`・`phase_status: working` であること（異なる場合は現在状態と差分を人間へ提示し、承認を得てから進める）。

## 手順

1. `ticket_status.py` で対象チケットを特定し、`index.md` の概要・AC・任せる範囲・未決事項を確認する。
2. 人間と確認して着手を妨げる未決事項を解消し、DoR（着手合意）の承認を得て `index.md` の `## DoR（着手合意）` を更新する。
3. 並行作業中の他チケットと変更予定ファイル・共有前提の重なりがないか事前確認する（進行中チケットが多い場合は必要時 `worker-low` へ横断スキャンを委譲可）。
4. 統合ブランチから `index.md` の `branch` 属性に記録された作業ブランチを作成・切替する（導入先に `AGENTS.md` マーカー外で Git worktree 方針が定義されている場合はその方針に従って作業環境を準備する）。
5. 作業ブランチ側で `update_frontmatter.py` により状態を更新し、`index.md` の `## 現在地` を更新する（全体一覧 `management/index.md` 等は作業ブランチ上で更新しない）。
   ```bash
   uv run <管理ルート>/scripts/update_frontmatter.py --file <チケットindex.md> --set status=in-progress --set phase=planning --set phase_status=working --json
   ```

## 完了条件と状態更新

* DoR が合意され作業ブランチへ切替済みであること。
* 作業ブランチ側で `status: in-progress` / `phase: planning` / `phase_status: working` へ更新されていること。

## 報告形式

* 切替先ブランチ名（および worktree パスがある場合はそのパス）
* 合意した DoR 要点
* 次スキル（`aico-ticket-plan`）の案内
