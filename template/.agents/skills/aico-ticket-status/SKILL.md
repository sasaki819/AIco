---
name: aico-ticket-status
description: 現在の作業ブランチ・チケット記録・差分を実物照合し、中断からの再開起点と推奨次スキルを提案する。
---

# aico-ticket-status

## 目的

現在の作業およびチケット状況を実物照合で把握し、中断からの再開起点と次に実行すべきスキルを一意に提案する。

## 入力

- 対象チケット ID（任意・省略可）

## 前提条件

- リポジトリ内に `aico-manifest.json` および `scripts/ticket_status.py` が存在すること。

## 手順

1. `ticket_status.py` を実行し、`aico-manifest.json`・現在の Git ブランチ・対象チケット（または進行中チケット候補一覧）・`plan.md` 進捗・未対応指摘件数・`git status`・推奨次スキルを実物照合で取得する。
   ```bash
   uv run <管理ルート>/scripts/ticket_status.py [--ticket <チケットID>] --json
   ```
2. 作業ブランチ上または対象チケット指定時は、必要に応じて `plan.md` の判断ログや統合ブランチから分岐した後の差分（`git diff <統合ブランチ>...HEAD`、未コミット差分も含む）の詳細を確認する（大規模差分や複数記録の要約が必要な場合は必要時 `worker-low` へ委譲可）。`...` を付けずに比べると、分岐後に他の作業で進んだ変更が混ざる。
3. 以下の対応表（`ticket_status.py` の判定結果と一致）に従い、推奨次スキルを提案する。ただし、手順 4 に当たる場合は読み替える。
   - `open / drafting / working` → `aico-ticket-start`
   - `in-progress / planning / working` → `aico-ticket-plan`
   - `in-progress / design / working` → `aico-ticket-design`
   - `in-progress / implementation / working` → `aico-ticket-implement`
   - `in-progress / closing / working` → `aico-ticket-close`
   - `in-progress / <phase> / reviewing` → `aico-review`
   - `in-progress / <phase> / triaging` → `aico-review-triage`
   - `in-progress / <phase> / fixing` → `aico-review-fix`
   - `in-progress / <phase> / re-reviewing` → `aico-review-recheck`
   - `done` / `cancelled`（未統合・一覧未反映時）→ `local-update` では、統合ブランチへのマージおよび一覧再生成（`aico-ticket-close` / `aico-ticket-cancel` の統合後手順）。`pr-only` では、PR / MR の統合待ち（統合後の一覧再生成は不要）。なお、完了後に統合前の PR / MR で修正を求められた場合は、`aico-ticket-close` の「4. 完了後に PR / MR で修正を求められた場合」へ進む
   - `done` / `cancelled`（統合・一覧反映済み。`pr-only` では統合済み）→ 追加作業不要（必要に応じ `aico-archive` や新規作業起点）
   - 対象チケットなし → 進行中チケット候補から選択、または新規作業起点（`aico-discuss`・`aico-create-ticket`・`aico-runbook-run` 等）を案内。`pr-only` では、未マージの進行中チケットが統合ブランチ上の候補に出ないため、PR / MR 一覧と作業ブランチの一覧で対象を探し、作業ブランチへ切り替えて確認し直すよう案内する
   - 不正な組み合わせ・状態不整合 → 自動進行せず異常状態を人間へ警告し、`aico-doctor` または人間承認後の状態補整を案内
4. 次の場合は、`ticket_status.py` の判定結果を読み替える。
   - **クロージング中のレビューを終えたチケット**：`phase_status` が `reviewing`・`triaging`・`re-reviewing` のまま残るため、スクリプトはレビューのスキルを返す。この 3 つのいずれかで、次の条件をすべて満たす場合は、`aico-ticket-close` を案内する。
     - 指摘ファイルに、未解決（`open` / `in-progress`）の指摘がない。
     - `review/index.md` の `## 指摘一覧` にも、未解決の指摘がない。一覧に残っている場合は、レビューの手順が途中で止まっている。スクリプトの推奨に従い、その指摘も対象に含める。
     - `phase_status` が `reviewing` の場合は、`review/index.md` の `## レビュー実施記録` の最後の行が、`closing` の「初回レビュー」である。ほかのフェーズまたは「再レビュー」であれば、これから行うレビューがまだ済んでいない。
   - **`pr-only` で完了・中止済みのチケット**：未統合と判定した場合、スクリプトは `aico-ticket-close` または `aico-ticket-cancel` を返すが、再実行せず PR / MR の統合待ちと案内する（完了後に統合前の PR / MR で修正を求められた場合は、`aico-ticket-close` の「4. 完了後に PR / MR で修正を求められた場合」へ進む）。スクリプトは、現在のブランチが統合ブランチかどうかだけで統合の有無を判定する。統合ブランチ以外で確認した場合は、最新の統合ブランチまたは PR / MR 一覧で確かめる。
   - **`local-update` で統合ブランチ上から照会した際に `open`（`aico-ticket-start`）と出たチケット**：統合ブランチの記録は `open` のまま残るため、すでに作業ブランチで進行・完了している場合も、スクリプトは `aico-ticket-start` を返す。リモートがある場合は、先に `git fetch` する。そのうえで、`branch` に記録された作業ブランチの有無と記録を `git show <作業ブランチ>:<管理ルート>/04.tickets/<チケットID>/index.md` 等（または作業ブランチへ切り替えて `ticket_status.py`）で確かめ、`status` が `done` / `cancelled` なら統合ブランチへのマージおよび一覧再生成、`in-progress` なら作業ブランチでの再開へ読み替える。

## 完了条件と状態更新

- 実物照合に基づく現在地と推奨次アクションが報告されていること。
- 状態変更は行わない（読み取り専用）。

## 報告形式

- 現在の Git ブランチと `git status` 要約
- 対象チケットの3軸状態（`status` / `phase` / `phase_status`）または進行中チケット候補一覧
- 完了済み／未完了ステップの要点および未対応指摘件数
- 次のアクションを `AGENTS.md` の選択肢提示ルールに沿って案内する
