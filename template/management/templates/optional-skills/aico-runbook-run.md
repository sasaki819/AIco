---
name: aico-runbook-run
description: Runbook 手順書に従って定常作業を実施し、実施記録・添付物・異常引き継ぎを残す。
---

# aico-runbook-run

## 目的

Runbook 手順書に従って定常作業を確実に実施し、実施記録と証跡（ログ・添付ファイル等）を所定のフォルダへ残す。

## 入力

- 対象 Runbook の `slug`（再開時は既存実施記録 ID `<runbook>/<record-id>` または `<record-id>`）

## 前提条件

- 現在の Git ブランチが、`local-update` では `integration_branch`、`pr-only` では管理用ブランチであること。
- 対象 `management/05.runbooks/<slug>/runbook.md` が存在すること。

## 手順

1. 新規実施時は `create_runbook_record.py` で実施記録フォルダを作成する（初期状態は `status: in-progress`）。
   ```bash
   uv run <管理ルート>/scripts/create_runbook_record.py --runbook <runbook> --slug <record-slug> --title "<件名>" --json
   ```
2. 手順書の前提条件・入力・各ステップを順に実施する（定型コマンド実行やログ抽出は推奨ワーカー `worker-low` へ委譲可）。実行ログや出力ファイル等の添付物は同じ実施記録フォルダ内へ格納し、相対リンクで参照する。
3. 完了条件を実物照合で検証し、プロジェクト固有の Markdown 規約・スキル（未定義かつ有効時のみ `aico-write-markdown` を適用、二重適用しない）に従って、実施した内容と検証した結果を実施記録本文へ書く。未検証の項目や、満たしていない完了条件がある場合は、人間へ判断を求め、判断結果と追跡先を記録する。
4. 異常や改善課題が見つかった場合は `aico-discuss` または `aico-create-ticket`（`--followup-from` 指定）へ引き継ぎ、`followups` へ記録する。人間が受け入れて、対応しないと決めたものは、引き継がない。`pr-only` では、引き継ぎ先も同じ管理用ブランチで作成する。
5. 実施結果に独立レビューが必要な場合は、`status` を `in-progress` にしたまま `aico-review` へ進み、`review/` 配下に証跡を残す。レビューと再確認を終え、未解決の指摘が 0 件になった後に、本スキルに戻って次の手順へ進む。
6. 人間の承認を得て、完了条件の結果に応じて「完了条件の結果と `status`」の表のとおり実施記録へ書き、`update_frontmatter.py` で `status` を更新する。本文の「次に行うこと」も、最新の内容に直す。`local-update` では、続けて `rebuild_indexes.py` で一覧を再生成する。
7. 変更のコミットを案内する。`pr-only` では、続けて PR / MR での統合も案内する。

### 完了条件の結果と `status`

| 完了条件の結果 | `status` | 実施記録に書くこと |
| :--- | :--- | :--- |
| すべて満たした | `done` | 検証した結果 |
| 満たしていないが、続きを行う | `in-progress` のまま | 次に行うこと |
| 満たしておらず、続きを行わない | `cancelled` | 打ち切る理由と、引き継ぎ先（ある場合） |
| 満たしていないが、人間が受け入れて終える | `done` | 受け入れた判断と理由 |

## 完了条件と状態更新

- 実施記録本文および添付物が整い、`status`（`in-progress` / `done` / `cancelled`）が、完了条件の結果に応じた値であること。`local-update` では、一覧も更新されていること。

## 報告形式

- 実施記録パスと `status`
- 完了条件の検証結果（実行環境・未確認事項を含む）
- 添付物一覧および引き継ぎ先（ある場合）
