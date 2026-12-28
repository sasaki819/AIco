---
name: aico-discuss
description: 相談・構想の壁打ちを進め、事実・仮説・合意事項・未決事項を議事録として構造化して記録する。
---

# aico-discuss

## 目的

相談・構想の壁打ちを整理し、経緯と結論を管理ルート配下の議事録へ構造化して残す。

## 入力

- 相談テーマ（新規作成時は `slug`・件名、継続時は既存議事録 ID またはパス）

## 前提条件

- 現在の Git ブランチが、`local-update` では `integration_branch`、`pr-only` では管理用ブランチであること（異なる場合は人間へ確認する）。
- 継続時は対象議事録の `status` が `open` または `in-progress` であること。

## 手順

1. 新規作成時は `create_discussion.py` で議事録を作成する。
   ```bash
   uv run <管理ルート>/scripts/create_discussion.py --slug <slug> --title "<件名>" --status in-progress --json
   ```
2. 関連する既存 ADR・議事録・コードを確認する（深い調査は `worker-high`、既存記録の横断確認は `worker-low` へ必要時委譲可）。
3. 確認した事実と仮説を分けて人間と議論し、プロジェクト固有の Markdown 規約・スキル（未定義かつ有効時のみ `aico-write-markdown` を適用、二重適用しない）に従って議事録本文（概要・背景・確認した事実と仮説・議論・合意事項と理由・未決事項・関連）を記録する。
4. 人間と結論を確認したうえで `update_frontmatter.py` により `status`（`in-progress` / `done` / `cancelled`）を更新する。
   ```bash
   uv run <管理ルート>/scripts/update_frontmatter.py --file <議事録パス> --set status=<status> --json
   ```
5. 必要に応じて `aico-create-adr` または `aico-create-ticket` へ接続し、参照を記録する。
   - **`local-update`**：相互 ID を紐づける。
   - **`pr-only`**：参照は、後から作成する ADR・チケットの側だけに記録し、議事録には書き足さない。議事録が未マージの間は、参照する ADR・チケットも同じ管理用ブランチで作成する（別のブランチからは参照できないため）。
6. `local-update` では、`rebuild_indexes.py` で一覧を再生成する。
   ```bash
   uv run <管理ルート>/scripts/rebuild_indexes.py --json
   ```

## 完了条件と状態更新

- 議事録本文が更新され、`status` が人間合意どおり（`in-progress` / `done` / `cancelled`）に反映されていること。`local-update` では、一覧も最新化されていること。

## 報告形式

- 議事録パスと更新後の `status`
- 合意要点と未決事項
- 次の推奨アクション（ADR 化・チケット起票・議論継続など）
