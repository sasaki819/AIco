---
name: aico-review
description: 独立コンテキストのワーカーへ委譲して成果物をレビューするか、人間レビュー指摘を記録し、チケット・Runbook 実施記録では指摘ファイルと実施履歴を更新する。
---

# aico-review

## 目的

作成担当セッションとは独立したコンテキストで成果物（チケットの現在フェーズ成果物、Runbook 実施記録、または手順書・ADR・議事録等の単一文書）をレビューし、品質と仕様整合を検証する。また、人間が作業中またはレビュー時に直接指摘を挙げた場合は、人間レビュー記録モードとして即採用（`in-progress`）または選別待ち（`open`）で記録する。

## 入力

- 対象チケット ID・Runbook 実施記録 ID（`<runbook>/<record-id>` 等）、または単一文書のファイルパス
- 対象範囲（省略時は現在フェーズの成果物および統合ブランチから分岐した後の差分（`git diff <統合ブランチ>...HEAD` および未コミット差分。`...` なしだと分岐後に進んだ他作業が混ざるため分岐後を比べる）、または対象記録と添付物一式）
- レビュー種別（既定：独立 AI レビュー。人間が直接指摘を挙げて記録する場合は「人間レビュー記録モード」）

## 前提条件

- **チケット対象時**：作業ブランチ上であること、`status: in-progress` であること。独立 AI レビュー時は `phase_status: reviewing`（人間レビュー記録モード時は `working` / `reviewing` / `re-reviewing` からの開始も可）。
- **Runbook 実施記録対象時**：`local-update` では統合ブランチ、`pr-only` では管理用ブランチ上であること、対象記録が `status: in-progress` であること。
- **単一文書対象時**：対象ファイルが存在すること。

## 手順

### 1. チケットおよび Runbook 実施記録：独立 AI レビュー（`review/` 管理あり）

1. 独立コンテキストのワーカー（**必須委譲**：原則 `worker-middle`、重要な設計レビュー時は `worker-high`）へ、許可編集範囲を対象配下の `review/`（チケット配下または Runbook 実施記録配下の `review/`）へ限定し、`AGENTS.md` のスリム委譲規約に沿ってレビューから指摘記録・一覧更新までを一貫委譲する。親セッションの自己追認で代用してはならない（外部 ACP / ローカルハーネス制約により `worker-*` やティア解決が利用できない場合は、利用可能な独立サブエージェント（例：`research`・`self` 等）および `inherit` へフォールバックし、実行環境と未確認事項を記録する）。
2. ワーカーは成果物を実物照合でレビューし、検出した各指摘を `create_review_finding.py` で1件1ファイル（`status: open`）として作成して、プロジェクト固有の Markdown 規約・スキル（未定義かつ有効時のみ `aico-write-markdown` を適用、二重適用しない）に従って対象・指摘内容と根拠を記入する。同一フェーズで追加ラウンド（例：人間レビュー修正後の独立 AI レビュー）を実施する場合は、1件目のみ `--next-round`（または明示的に `--round <N+1>`）を指定し、2件目以降は同じ `--round <N+1>` を指定する。
   ```bash
   uv run <管理ルート>/scripts/create_review_finding.py --target <対象> [--next-round|--round <N>] --slug <slug> --title "<件名>" --severity <critical|major|minor> --reviewer "<実施者>" --json
   ```
3. ワーカーは `record_review_run.py` で `review/index.md` の初期化（Runbook 実施記録で指摘 0 件の場合も含む）および `## レビュー実施記録` の追記を行い、`rebuild_indexes.py --scope reviews --target <対象>` で `## 指摘一覧` を再生成したうえで、親セッションへは件数・重要度別内訳・各指摘の 1 行サマリ一覧・実行環境・未確認事項のみを返却する（ワーカー側のサンドボックス制約等で編集不可の場合は、制約理由と指摘内容を明記して親セッションへ引き継ぐ）。比較基点には、レビューした差分の元になるコミットのハッシュを書き、未コミットの変更も対象にした場合は `(+uncommitted)` を付ける。
   ```bash
   uv run <管理ルート>/scripts/record_review_run.py --target <対象> --kind initial [--round <N>] --reviewer "<実施者>" --base-commit "<比較基点>" --env "<実行環境>" --unverified "<未確認事項>" --json
   ```
4. 親セッションはワーカーの返却結果を受け、チケット対象時は指摘が1件以上あれば `phase_status: triaging` へ更新し、0件であれば人間承認のうえ次フェーズの `working` へ進める（`closing` の場合は変更せず、`aico-ticket-close` で完了を確定する）。Runbook 実施記録時は `phase_status` を更新せず、0件であれば `aico-runbook-run` に戻って完了を確定する。

### 2. チケットおよび Runbook 実施記録：人間レビュー指摘の記録モード

人間が作業中またはレビュー時に直接指摘を挙げた場合は、独立ワーカーへ委譲せず以下の手順で記録する。

1. 人間の指摘内容を確認し、各指摘を `create_review_finding.py` で1件1ファイルとして作成する。即座に修正対応へ進む場合は `--status in-progress`（最初から採用済み）、後から選別したい場合のみ `--status open` を指定する。同一フェーズで次ラウンドを開始する場合は 1 件目のみ `--next-round`、2 件目以降は同じ `--round <N+1>` を指定する。
   ```bash
   uv run <管理ルート>/scripts/create_review_finding.py --target <対象> [--next-round|--round <N>] --slug <slug> --title "<件名>" --severity <critical|major|minor> --reviewer "human" --status in-progress --json
   ```
2. プロジェクト固有の Markdown 規約・スキル（未定義かつ有効時のみ `aico-write-markdown` を適用、二重適用しない）に従って対象・指摘内容と根拠・採否判断（人間直接指摘のため採用）を記入する。
3. `record_review_run.py` で実施記録を追記し（`--reviewer` は `human` または人間の氏名。比較基点の書き方は、独立 AI レビューの手順 3 と同じ）、`rebuild_indexes.py --scope reviews --target <対象>` で指摘一覧を再生成する。
   ```bash
   uv run <管理ルート>/scripts/record_review_run.py --target <対象> --kind initial [--round <N>] --reviewer "human" --base-commit "<比較基点>" --env "<実行環境>" --unverified "<未確認事項>" --json
   ```
4. チケット対象時は、登録した指摘の状態に応じて `update_frontmatter.py` で遷移する（`working` / `reviewing` / `re-reviewing` から `fixing` への直接遷移は `--force` 不要）。
   - `--status in-progress` で即採用した場合 → `phase_status: fixing` へ更新し、`aico-review-fix` を案内する。
   - `--status open` で選別待ちとした場合 → `phase_status: triaging` へ更新し、`aico-review-triage` を案内する（`working` から開始した場合は先に `reviewing` を経由する）。

### 3. 単一文書（Runbook 手順書・ADR・議事録等、`review/` なし）

1. 独立コンテキストのワーカー（**必須委譲**：原則 `worker-middle`、重要設計時は `worker-high`、変更可否：読み取り専用）へ、`AGENTS.md` のスリム委譲規約に沿ってレビューを委譲する。
2. 検出した指摘・改善案・実行環境・未確認事項を人間へ報告する（`review/findings/` 作成や状態更新は行わない）。

## 完了条件と状態更新

- 独立ワーカーによるレビューまたは人間レビュー指摘の記録が完了していること。
- チケット対象時：
  - AI レビュー指摘あり → `<phase> / triaging`
  - 人間レビュー即採用（`in-progress`）→ `<phase> / fixing`
  - 指摘なし → 合意した次フェーズ `working`（`closing` 時は変更せず `aico-ticket-close` へ）
- Runbook 実施記録対象時：実施記録追記および指摘ファイル作成（`phase_status` なし）。指摘なし → `aico-runbook-run` へ。
- 単一文書対象時：状態変更なし。

## 報告形式

- レビュー対象（チケット時はフェーズ・ラウンド、Runbook 実施記録時はラウンド）と実施モード（独立 AI / 人間記録）
- 検出・記録した指摘件数（重要度別内訳）と要点
- 確認した実行環境および未確認事項
- 次のアクションを `AGENTS.md` の選択肢提示ルールに沿って案内する（例：`aico-review-triage` / `aico-review-fix` / 次フェーズ進行 / Runbook 実施記録で指摘なしなら `aico-runbook-run`）
