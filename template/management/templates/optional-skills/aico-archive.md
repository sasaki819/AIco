---
name: aico-archive
description: 参照頻度の低い完了済み記録（議事録・ADR・チケット・Runbook）を各区分の archived/ へ安全に移動し、双方向リンクを更新する。`local-update` では、一覧も更新する。
---

# aico-archive

## 目的

完了・廃止済みの管理記録を各区分の `archived/` へ移動し、管理ルート配下の相対リンク追従を安全に完了する。`local-update` では、一覧再生成も同時に行う。

## 入力

- アーカイブ対象の記録 ID またはパス（Runbook 実施記録は `<runbook>/<record-id>`、一意な `<record-id>`、または相対パス）

## 前提条件

- 現在の Git ブランチが、`local-update` では `integration_branch`、`pr-only` では管理用ブランチであること。
- 対象記録がアーカイブ可否基準を満たしていること。
  - 議事録・チケット・Runbook 実施記録：`status` が `done` または `cancelled`。
  - ADR：`status` が `deprecated` または `cancelled`（`accepted`・`open` は不可）。
  - Runbook 手順書：配下の `records/` に `status: in-progress` の実施記録が残っていないこと。

## 手順

1. 未統合のブランチが、対象記録への参照を加えていないかを確かめる。アーカイブは、実行したブランチのリンクしか書き換えないため、確かめずに進めると、そのブランチを統合した後にリンクが切れる。
   ```bash
   git branch -a --format='%(refname:short)' --no-merged HEAD
   git diff --name-only -G'<記録ID>' HEAD...<ブランチ> -- <管理ルート>
   ```
   - リモートがある場合は、先に `git fetch` する。別の clone から push されたブランチは、`git fetch` するまで見つからない。
   - 1 つ目のコマンドで未統合のブランチを挙げ、それぞれに 2 つ目のコマンドを実行する。ファイルが表示されたブランチは、参照を加えている。
   - 見つかったブランチが統合済みであれば除く。squash や rebase で統合したブランチは、残っていれば、統合済みでも見つかるためである。統合済みかどうかは、統合ブランチにある、そのブランチのチケットの `status`（`done` / `cancelled`）か、PR / MR 一覧で確かめる。
   - 未統合のブランチが参照を加えていれば、そのブランチを統合してからアーカイブする（`local-update` では、統合した後に `aico-ticket-close` の「2. 統合ブランチ側」を行う）。作業中でまだ統合できない場合は、完了を待つか、先にアーカイブして後で直すかを、人間に確認する。
2. 推奨ワーカー（`worker-low`）またはメインセッションで、`--dry-run` を実行して移動先とリンク影響範囲を確認する。
   ```bash
   uv run <管理ルート>/scripts/archive_record.py --target <対象> --dry-run --json
   ```
3. 移動元・移動先パスおよび書き換え対象の外部・内部リンク件数を人間へ提示し、実行承認を得る。
4. 人間の承認後、本実行を行い `archived/` への移動と双方向相対リンク追従を一貫実施する（`local-update` では、一覧再生成も同時に行われる）。
   ```bash
   uv run <管理ルート>/scripts/archive_record.py --target <対象> --json
   ```
5. 終了コード `0` を確認し、必要に応じ `doctor.py` でリンク切れがないことを確認する。

参照を加えたブランチより先にアーカイブした場合は、そのブランチを統合した後に、`doctor.py` がリンク切れを `ERROR` で示す。リンク先を `archived/` のパスに直す。

## 完了条件と状態更新

- 対象記録が所定の `archived/` 配下へ移動し、被参照リンク・内部リンクが更新されていること。`local-update` では、各区分一覧・ダッシュボードも更新されていること。
- 記録自体の `status` は変更しない。

## 報告形式

- 移動元パスおよび移動先パス
- 参照を加えた未統合のブランチの有無
- 更新した外部リンク・内部リンク件数
- 一覧再生成の結果（`local-update` の場合）
