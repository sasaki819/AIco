---
name: aico-create-runbook
description: 繰り返し実施する定常作業を手順書（Runbook）として作成または改訂する。`local-update` では、一覧も更新する。
---

# aico-create-runbook

## 目的

繰り返し実施する定常作業を再現可能な手順書（Runbook）として資産化・改訂する。

## 入力

- Runbook の `slug`・件名・対象手順（改訂時は既存 `slug`）

## 前提条件

- 現在の Git ブランチが、`local-update` では `integration_branch`、`pr-only` では管理用ブランチであること。

## 手順

1. 新規作成時は `create_runbook.py` で手順書雛形を生成する。
   ```bash
   uv run <管理ルート>/scripts/create_runbook.py --slug <slug> --title "<件名>" --json
   ```
2. 既存資料や過去ログから手順を構造化する必要がある場合は、必要時 `worker-middle` または `worker-low` へ委譲する。
3. プロジェクト固有の Markdown 規約・スキル（未定義かつ有効時のみ `aico-write-markdown` を適用、二重適用しない）に従って `runbook.md` の各見出し（概要・前提条件・入力・手順・完了条件・異常時の対応・改訂履歴）を記入・改訂し、人間へ提示して承認を得る。
4. 改訂時は、本文を直した後に、`update_frontmatter.py` で `updated` を現在日時にする（本文だけを直しても、自動では変わらない）。
   ```bash
   uv run <管理ルート>/scripts/update_frontmatter.py --file <runbook.md> --set updated=now --json
   ```
5. `local-update` では、`rebuild_indexes.py` で一覧を再生成する。
   ```bash
   uv run <管理ルート>/scripts/rebuild_indexes.py --json
   ```

## 完了条件と状態更新

- `management/05.runbooks/<slug>/runbook.md` が人間承認済みで保存されていること（手順書に `status` は設けない）。`local-update` では、`05.runbooks/index.md` およびダッシュボードも更新されていること。

## 報告形式

- Runbook パス
- 作成・改訂の要点
- 一覧再生成の結果（`local-update` の場合）
