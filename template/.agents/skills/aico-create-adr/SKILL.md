---
name: aico-create-adr
description: 複数作業へ影響する重要な設計判断を ADR として記録し、既存 ADR との整合および置換関係を保つ。
---

# aico-create-adr

## 目的

複数作業へ影響する設計判断を ADR（Architecture Decision Record）として記録し、既存判断との整合を維持する。

## 入力

- 決定テーマ、`slug`、件名
- 関連する議事録 ID・チケット ID（任意）
- 置換対象の旧 ADR ID（任意）

## 前提条件

- **`local-update`**：原則として `integration_branch` 上であること（作業ブランチ上の議論から発生した場合は、統合ブランチへ切り替えて記録するか記録タイミングを人間へ確認する）。
- **`pr-only`**：管理用ブランチ上であること。チケットの作業中に生じた ADR は、作業中のチケットと同じ作業ブランチで作成し、`--ticket` にそのチケットを指定する（参照は ADR の側だけに記録され、チケットの `adrs` への追加は不要）。ただし、早く共有したい場合と、既存 ADR を置換する場合は、「作業中の ADR を先に統合する場合」に従う。

## 手順

1. 既存 ADR に重複や矛盾がないか確認する（必要時は `worker-low` で既存 ADR 確認、`worker-high` で代替案比較・影響調査を実施可）。
2. `create_adr.py` で ADR ファイルを作成する（初期状態は原則 `open` とし、未承認ドラフト段階で `--supersedes` は指定しない）。`local-update` で作業中のチケットを `--ticket` に指定すると、統合ブランチにあるチケットの記録にも参照が加わる。作業ブランチを統合するときに競合した場合は、`aico-ticket-close` の手順で解消する。
   ```bash
   uv run <管理ルート>/scripts/create_adr.py --slug <slug> --title "<件名>" --status open [--discussion <議事録ID>] [--ticket <チケットID>] --json
   ```
3. プロジェクト固有の Markdown 規約・スキル（未定義かつ有効時のみ `aico-write-markdown` を適用、二重適用しない）に従って本文（概要・背景・決定事項・採用理由・採用しなかった案・影響と見直し条件・関連）を記入し、人間へ提示して承認を得る。
4. 人間承認後、`update_frontmatter.py` で `status` を `accepted`（検討継続時は `open`）へ更新する。既存 ADR を置換する場合は、承認後の `accepted` 確定時に `--supersedes` を指定して旧 ADR を `deprecated`＋`superseded_by` へ同時更新する。
   ```bash
   uv run <管理ルート>/scripts/update_frontmatter.py --file <ADRパス> --set status=accepted [--supersedes <旧ADR_ID>] --json
   ```
5. `local-update` では、`rebuild_indexes.py` で一覧を再生成する。

### 作業中の ADR を先に統合する場合（`pr-only`）

1. 作業途中の変更を作業ブランチへコミットし、最新の統合ブランチから管理用ブランチを作成して切り替える（導入先に Git worktree 等の方針がある場合はその方針に従う）。コミットせずに切り替えると、作業中の記録が ADR の PR / MR に混ざるおそれがある。
   - コミットする前に、`plan.md` へ、未完了のステップとして「ADR（<件名>）の統合後に、`aico-create-adr` に従って、統合ブランチを取り込み、リンクを記録する」を加える。中断しても、残りの作業がわかるようにするためである。
   - 作業ブランチに ADR をすでに作成していた場合は、その ADR も含めて作業ブランチへ一時コミット（または作業ツリー外へ退避）してから切り替える。
2. 管理用ブランチで、上の手順 1〜4 に従って ADR を作成する。作業中のチケットが未マージの場合は参照できないため、`--ticket` を指定しない。
   - 作業ブランチに作成済みの ADR を移す場合は、`git checkout <作業ブランチ> -- <ADRパス>`（または退避ファイル）で配置し、frontmatter の `tickets` に加えて本文 `## 関連` にある未マージのチケット・議事録・同ブランチ作成の別 ADR への相対リンクを除去する。作業ブランチで `--supersedes` を実行済みだった場合は、管理用ブランチ側で `update_frontmatter.py` の `--supersedes` をやり直す。
3. `doctor.py` でリンク切れがないことを確かめ、PR / MR で統合ブランチへ統合する。
4. 作業ブランチへ戻り、残っていた ADR 側の変更を整理したうえで、最新の統合ブランチを取り込む。
   - 先に作業ブランチへ ADR を作成していた場合は、取り込む前に、作業ブランチ上の ADR 本体（追跡済みなら `git rm`、未追跡なら削除）、旧 ADR への `--supersedes` 変更、および `index.md`・`plan.md`・`notes/` に書かれた未統合 ADR への参照を除去してコミットする。
5. チケットに ADR の ID と本文のリンクを記録し、手順 1 で加えたステップを `- [x]` にする。
   ```bash
   uv run <管理ルート>/scripts/update_frontmatter.py --file <チケットindex.md> --add adrs=<ADR_ID> --json
   ```

## 完了条件と状態更新

- ADR 本文が完成し、`status`（`open` / `accepted`）および必要に応じた旧 ADR の `deprecated`・`superseded_by`・関連する参照が整合していること。`local-update` では、一覧も整合していること。

## 報告形式

- ADR パスと `status`
- 決定事項の要旨
- 置換した旧 ADR（ある場合）と関連記録
