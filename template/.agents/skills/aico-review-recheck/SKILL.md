---
name: aico-review-recheck
description: 独立コンテキストのワーカーへ委譲して指摘修正を実物照合し、解消確認・差し戻し・新規指摘登録を行う。
---

# aico-review-recheck

## 目的

修正担当セッションとは独立したコンテキストで採用指摘の修正内容を実物照合し、解消確認・差し戻し・新規指摘の記録を行う。

## 入力

- 対象チケット ID または Runbook 実施記録 ID（省略可）

## 前提条件

- **チケット対象時**：作業ブランチ上であること、`status: in-progress`・`phase_status: re-reviewing` であること。
- **Runbook 実施記録対象時**：`local-update` では統合ブランチ、`pr-only` では管理用ブランチ上であること、`review/findings/` に修正済みの `status: in-progress` 指摘が存在すること。

## 手順

1. `status: in-progress` の指摘一覧と修正差分を対象に、独立コンテキストのワーカー（**必須委譲**：原則 `worker-middle`、重要な設計レビュー時は `worker-high`）へ、許可編集範囲を対象配下の `review/` へ限定し、`AGENTS.md` のスリム委譲規約に沿って独立再確認から指摘記録・一覧更新までを一貫委譲する（外部 ACP / ローカルハーネス制約により `worker-*` やティア解決が利用できない場合も、親セッションの自己追認を行わず、利用可能な独立サブエージェント（例：`research`・`self` 等）および `inherit` へフォールバックし、実行環境と未確認事項を記録する）。
2. ワーカーは修正内容を実物照合し、各指摘ファイルの `## 独立再確認結果` に確認結果・実行環境・未確認事項を記録する。2 回目以降の再確認では、前回の結果を残したまま、日時を付けて追記する。
   - 問題が解消した指摘：`update_frontmatter.py` で `status: done` へ更新する。
   - 修正不十分な指摘：`status: in-progress` のまま差し戻し理由を追記する。
3. ワーカーは再確認中に新たな問題を発見した場合、次ラウンド（`round<N+1>`）の新規指摘ファイル（`status: open`）を作成する。同一再確認で複数件の新規指摘を作成する場合は、1件目のみ `--next-round`（または明示的に `--round <N+1>`）を指定し、2件目以降は同じ `--round <N+1>` を指定してラウンド番号の飛びを防ぐ。
   ```bash
   uv run <管理ルート>/scripts/create_review_finding.py --target <対象> --next-round --slug <slug> --title "<件名>" --severity <critical|major|minor> --reviewer "<実施者>" --json
   ```
4. ワーカーは `record_review_run.py --kind recheck` で `review/index.md` の実施記録を追記し、`rebuild_indexes.py --scope reviews --target <対象>` で指摘一覧を再生成したうえで、親セッションへは解消／差し戻し／新規指摘の件数・各指摘の 1 行サマリ・実行環境・未確認事項のみを返却する（ワーカー側のサンドボックス制約等で編集不可の場合は、制約理由と再確認結果を明記して親セッションへ引き継ぐ）。手順 3 で新規指摘を作成した場合は、`--round` に再確認の対象としたラウンドを指定する（省略すると、新規指摘のラウンドで記録される）。比較基点には、レビューした差分の元になるコミットのハッシュを書き、未コミットの変更も対象にした場合は `(+uncommitted)` を付ける。
   ```bash
   uv run <管理ルート>/scripts/record_review_run.py --target <対象> --kind recheck [--round <N>] --reviewer "<実施者>" --base-commit "<比較基点>" --env "<実行環境>" --unverified "<未確認事項>" --json
   ```
5. 親セッションはワーカーの返却結果を受け、チケット対象時は結果に応じて状態を更新する。Runbook 実施記録時は `phase_status` を更新せず、未解決指摘が 0 件になれば `aico-runbook-run` に戻って完了を確定する。
   - 新規指摘（`open`）あり → `phase_status: triaging`
   - 差し戻し（`in-progress`）あり（新規指摘なし）→ `phase_status: fixing`
   - 当該フェーズの未解決指摘が 0 件 → 人間承認のうえ、合意した次フェーズの `working`（`closing` の場合は変更せず、`aico-ticket-close` で完了を確定する）、または同一フェーズで別レビュアーによる追加ラウンド（例：人間指摘の修正後に独立 AI レビューを追加実施）を行う場合は `phase_status: reviewing` へ更新し `aico-review` へ進む

## 完了条件と状態更新

- 独立再確認結果がすべての対象指摘および `review/index.md` へ記録され、指摘一覧が再生成されていること。
- チケット対象時：新規指摘あり → `<phase> / triaging`、差し戻しあり → `<phase> / fixing`、全件確認完了 → 合意した次フェーズ `working`（`closing` 時は変更せず `aico-ticket-close` へ）または追加ラウンド実施時は `<phase> / reviewing`。
- Runbook 実施記録対象時：解消指摘を `done`・新規指摘を `open` 作成（`phase_status` なし）。未解決指摘が 0 件 → `aico-runbook-run` へ。

## 報告形式

- 解消件数・差し戻し件数・新規指摘件数
- 確認した実行環境および未確認事項
- 更新後の状態と、次のアクションを `AGENTS.md` の選択肢提示ルールに沿って案内する（追加ラウンド `aico-review` や次フェーズ進行、Runbook 実施記録での `aico-runbook-run` を含む）
