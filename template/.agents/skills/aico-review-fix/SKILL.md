---
name: aico-review-fix
description: 人間が採用した（in-progress）レビュー指摘をすべて修正し、修正内容と関連コミットを記録する。
---

# aico-review-fix

## 目的

人間が採用したレビュー指摘（`status: in-progress`）をすべて修正・検証し、各指摘ファイルへ修正経緯を記録する。

## 入力

- 対象チケット ID または Runbook 実施記録 ID（省略可）

## 前提条件

- **チケット対象時**：作業ブランチ上であること、`status: in-progress`・`phase_status: fixing` であること。
- **Runbook 実施記録対象時**：`local-update` では統合ブランチ、`pr-only` では管理用ブランチ上であること、`review/findings/` に `status: in-progress` の指摘が存在すること。

## 手順

1. `review/findings/` から `status: in-progress` の指摘をすべて抽出する。
2. 各指摘に対して修正と必要なテスト検証を実施する（推奨ワーカー：原則 `worker-middle`、定型修正は `worker-low`、難原因の修正は `worker-high`）。
   - 修正だけのコミットは必須としない。クロージングで、ほかの変更とまとめてコミットしてよい。Runbook 実施記録では、`aico-runbook-run` で完了を確定した後に、まとめてコミットしてよい。
   - 途中でコミットする場合は、修正と検証を終えてから、人間の了承を得て行う。
3. プロジェクト固有の Markdown 規約・スキル（未定義かつ有効時のみ `aico-write-markdown` を適用、二重適用しない）に従い、各指摘ファイルの `## 修正内容` に修正概要と関連コミットを記録する。なお、指摘の `status` は独立再確認が完了するまで `in-progress` のまま維持する。
   - 関連コミットには、コミットした場合は、そのハッシュを書く。コミットしていない場合は、「未コミット（比較基点 `<ハッシュ>` からの差分）」と書く。後でコミットしても、書き直さなくてよい。
   - コミットしていない場合は、修正概要に、直したファイルと箇所も書く。差分には、修正以外の変更も含まれるためである。
   - 差し戻された指摘を直した場合は、前回の内容を残したまま、日時を付けて追記する。
4. すべての採用指摘への修正が完了したら人間へ報告し、チケット対象時は `update_frontmatter.py` で `phase_status: re-reviewing` へ更新する（Runbook 実施記録時は `phase_status` を更新しない）。
   ```bash
   uv run <管理ルート>/scripts/update_frontmatter.py --file <チケットindex.md> --set phase_status=re-reviewing --json
   ```

## 完了条件と状態更新

- すべての採用指摘が修正され、`## 修正内容` が記録されていること（各指摘の `status` は `in-progress` 維持）。
- チケット対象時：`<phase> / re-reviewing` へ更新されていること。

## 報告形式

- 修正した指摘 ID 一覧
- 関連コミットとテスト検証結果（実行環境・未確認事項を含む）
- 次のアクションを `AGENTS.md` の選択肢提示ルールに沿って案内する（推奨：`aico-review-recheck`）
- 工程完了時は `AGENTS.md` のセッションリセット案内を適用する
