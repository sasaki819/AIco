---
id: 20261223-034408-discussion-protected-branch-and-team-workflow
title: 保護ブランチ環境向けの PR 型運用とダッシュボード公開方針の検討
status: done
created: 2026-12-23 03:44:08
updated: 2026-12-27 01:05:11
tickets:
  - 20261223-050409-ticket-ci-doctor-detached-head-fix
  - 20261223-050409-ticket-pr-only-workflow-mode
  - 20261223-050409-ticket-dashboard-html-json-and-pages
  - 20261223-050409-ticket-docs-rebase-index-conflict-guide
  - 20261227-010511-ticket-pr-only-skills-and-docs
adrs:
  - 20261223-050356-adr-pr-only-workflow-and-dashboard-policy
---

# 保護ブランチ環境向けの PR 型運用とダッシュボード公開方針の検討

## 概要

統合ブランチが保護され、すべての変更に PR / MR の承認が必要な環境で AIco を使えるようにする方針を検討した。  
単一の運用モード切替で「PR 型」を追加し、共有ファイルへの書き込み排除と主体別の情報源分離（AI＝JSON、担当者＝ローカル HTML、管理者・他メンバー＝Pages HTML＋PR / MR 一覧）によってゼロコンフリクトと一体管理を両立する計画で合意し、ADR 1 件と実装チケット 4 件（`v0.6.0` 目標）へ整理した。

## 背景

- 保護ブランチ環境での適用検証が、約 1 か月以内（2027-01 下旬まで）に始まる見込みである。
- 現行の AIco は、起票・共有記録・一覧更新を統合ブランチ上で直接行う前提であり、直接 push できない環境では成り立たない。
- 保留中の議事録 [20261205-204527-discussion-git-rebase-and-index-conflict-handling](20261205-204527-discussion-git-rebase-and-index-conflict-handling.md)（一覧競合への対応方針）は論点が重なるため、本議事録で引き継いで扱う。

## 確認した事実と仮説

- **確認した事実（適用環境の前提、2026-12-23 に人間へ確認）**：
  - 人数は想定を置かず、汎用性を維持する。
  - GitHub と GitLab の両方を対象とし、CI は使える前提でよい。
  - 統合ブランチは固定せず、`aico-manifest.json` の `integration_branch` に従う。
  - マージ方式（merge / squash / rebase）は適用先プロジェクトに任せる。
  - Git サーバーの画面で一覧を見たい利用者がいる想定であり、任意オプションとして Pages でダッシュボードを公開できるようにしたい。
  - 議事録や ADR だけの変更にも PR / MR の承認が必要である。
- **確認した事実（v0.5.1 の実コード）**：
  - `create_*`・`archive_record.py`・`rebuild_indexes.py`（対象指定の `--scope reviews` を除く）は統合ブランチ上での実行を要求する。`--allow-non-integration` で個別に解除できる。
  - `update.py` も統合ブランチを要求し、解除オプションがない。
  - `check_index_freshness()` はブランチを取得できない場合（detached HEAD）に全一覧を検査する。このため、PR / MR の CI では正しい変更でも鮮度ドリフトの `WARN` が出て、`--strict` で失敗し得る（CI 上の再現は未確認）。
  - `sync_bidirectional_ref()` は起票時などに参照先の既存記録も書き換えるため、同じ議事録や ADR に並行して紐づけると競合し得る。
  - 統合ブランチ前提の記述は、方針・仕様・ユーザーガイド・`AGENTS.md` と複数の `aico-*` スキルに広く存在する。
- **仮説**：
  - 一覧の自動生成領域を固定化し相互参照を片方向化すれば、一覧・参照の競合がなくなり、CI に保護ブランチへの push 権限を与える必要もなくなる。
  - squash / rebase マージでは作業ブランチのコミットが統合ブランチの履歴に残らないため、状態・完了判定を Git の履歴だけに頼ると誤る可能性がある。

## 議論・合意事項と理由

### 合意事項（2026-12-23）

- **運用モード（2 択）**：案 1 を採用し、「直接コミット型（既定）」と「PR 型」の 2 択とする。3 軸 12 通りの検証・説明負担を抑えるためである。
- **PR 型での起票と進め方**：起票から完了までを 1 つの PR / MR にまとめることを基本とし、すぐ着手しない課題の共有用に起票だけを先にマージする形も認める。作業ブランチは統合ブランチから切り、短期間でマージできる粒度に分けることをガイドで推奨する。
- **人向け一覧の HTML 一本化と AI 向け JSON**：人向けの端末 CLI 一覧は作らず、同一集計基盤からローカル生成 HTML と AI 向け JSON を出力する構成へ一本化する。Pages での公開も同一 HTML を用いる。
- **情報源の役割分担（3 者分離）**：
  - **AI**：Git 追跡された原本とスクリプトの JSON 出力（逆参照込み）を参照する（生成 HTML は読まない）。
  - **チケット担当者**：作業ブランチの原本とローカル生成 HTML（開いているブランチ基準）を参照する。
  - **管理者・他メンバー**：統合ブランチ基準の Pages HTML（確定済み記録・起票済みバックログ）を参照し、未マージの進行中（WIP）作業は Git サーバーの PR / MR 一覧または外部トラッカーで確認する。
- **不採用とした仕組みと理由**：
  - **リモートブランチ走査と担当者表示**：作業途中の push を前提としやすく短命な feature 運用や push 流儀の多様性と衝突するため、`v0.6.0` には入れない。
  - **記録だけの先行マージ（専用補助スクリプト）**：同一チケット記録が統合ブランチと作業ブランチへ分岐して自己競合・逆取り込み負荷を生み、PR 承認コストと成果物・記録の一体管理原則（`05.branching.md`）にも反するため取りやめる。途中中断や過大スコープ時は、完了可能な範囲で区切って閉じる手順（「区切って閉じる」）をガイドで案内する。
- **適用検証までの範囲とリリース**：CI 誤検知修正・PR 型運用モード・HTML / JSON ダッシュボード（Pages 公開例含む）・直接コミット型 rebase 競合手順の 4 チケットをまとめて `v0.6.0` として適用検証の開始前に用意する。
- **直接コミット型での一覧競合**：再生成手順（`rebuild_indexes.py --allow-non-integration`）をガイドへ追記するにとどめ、マージドライバは用意しない。競合に困るチームは PR 型を選べるためである。
- **AIco リポジトリ自身の方針**：`AGENTS.md` のマーカー外に `--rebase-merges` を使う方針を記載する。
- **引き継ぎ元の議事録**：本議事録への移管を記録し、`done` とする。

### 検討した選択肢

| 案 | 内容 | 利点 | 課題 |
| :--- | :--- | :--- | :--- |
| **案 1：単一の運用モード（採用）** | 「直接コミット型（既定）」と「PR 型」の 2 択とし、一覧・相互参照の扱いもモードに連動させる | 設定と検証の組み合わせが 2 通りで済む | 細かい組み合わせは選べない |
| **案 2：3 軸の個別設定** | ブランチ・一覧・相互参照の方式を独立に設定する | 柔軟性が高い | 2×3×2＝12 通りとなり、検証と説明の負担が大きい |
| **案 3：ガイドのみ** | `--allow-non-integration` を使う手順を案内する | 実装が不要 | 一覧競合と CI の誤検知が残り、`update` も対応できない |

### PR 型の動作方針

細部は各チケットの計画・設計工程で確定する。

| 項目 | 動作 |
| :--- | :--- |
| 変更系の操作 | 統合ブランチ以外で実行する。議事録や ADR だけの変更も管理用ブランチから PR / MR を出す |
| 一覧ファイル | 自動生成領域を固定の案内文とし、最新の一覧は HTML ダッシュボードまたは JSON で見る |
| 相互参照 | 新しい記録の側だけに書き、逆方向（Backlinks）は表示・集計時に計算する |
| 成果物と記録 | 作業ブランチで一体管理を維持する（記録だけの先行マージは行わない） |
| CI での診断 | detached HEAD でも PR / MR を判別し、一覧の鮮度を誤検知しない |
| マージ方式 | どの方式でも動くよう、状態・完了は Git の履歴ではなくチケット記録から判定する |

### ダッシュボードの動作方針

細部はチケット 3 の計画・設計工程で確定する。

- 読み取り専用の単一 HTML と、同一データの AI 向け JSON（逆参照込み）を生成するスクリプトを用意する。HTML は Git で追跡せず AI 走査対象からも隔離する。
- 表示対象は実行時に開いているブランチ上の管理記録原本とする（リモートブランチ走査は行わない）。
- Pages での公開は任意オプションとし、GitHub と GitLab の CI 設定例を提供する。
- 管理記録には非公開情報が含まれ得るため、閲覧範囲を制限できない環境では CI Artifact またはローカル生成で代替する注意書きを明記する。

### 実装チケット分割と着手順（`v0.6.0`）

| 順 | チケット | 主な内容 | 依存 |
| :---: | :--- | :--- | :--- |
| 1 | [20261223-050409-ticket-ci-doctor-detached-head-fix](../04.tickets/20261223-050409-ticket-ci-doctor-detached-head-fix/index.md) | CI の detached HEAD 誤検知修正と GitHub / GitLab CI 設定例 | なし |
| 2 | [20261223-050409-ticket-pr-only-workflow-mode](../04.tickets/20261223-050409-ticket-pr-only-workflow-mode/index.md) | PR 型運用モード・一覧固定・片方向参照と逆参照基盤・`update` 対応・スキルと文書の更新 | 1 |
| 3 | [20261223-050409-ticket-dashboard-html-json-and-pages](../04.tickets/20261223-050409-ticket-dashboard-html-json-and-pages/index.md) | Git 管理外 HTML ダッシュボード・AI 向け JSON 出力・Pages 公開例と注意書き | 2 |
| 4 | [20261223-050409-ticket-docs-rebase-index-conflict-guide](../04.tickets/20261223-050409-ticket-docs-rebase-index-conflict-guide/index.md) | 直接コミット型での rebase 一覧競合解消手順と本体 `AGENTS.md` の `--rebase-merges` 方針追記 | なし |

## 未決事項

本議事録の未決事項はすべて各実装チケットの `aico-ticket-plan` へ引き継いだ。

- 運用モードの設定キー名・値、PR 型での起票〜着手連携および `tools/aico update` 実行手順（チケット 2）。
- `doctor.py` の CI モード引数名・環境変数判定順（チケット 1）。
- ダッシュボードのサブコマンド名・出力パス・リンク方式（チケット 3）。
- 今回対象外とした機能（リモートブランチ走査・`ci-managed`・任意 Git Hooks・ファストトラック・自律ループ契約）は、適用検証後の需要を踏まえて別途検討する。

## 関連

- 引き継ぎ元の議事録：[20261205-204527-discussion-git-rebase-and-index-conflict-handling](20261205-204527-discussion-git-rebase-and-index-conflict-handling.md)
- 現行のブランチ方針：[05.branching.md](../../docs/02.policy/05.branching.md)
- ADR：[20261223-050356-adr-pr-only-workflow-and-dashboard-policy](../03.adr/20261223-050356-adr-pr-only-workflow-and-dashboard-policy.md)
- 実装チケット 1：[20261223-050409-ticket-ci-doctor-detached-head-fix](../04.tickets/20261223-050409-ticket-ci-doctor-detached-head-fix/index.md)
- 実装チケット 2：[20261223-050409-ticket-pr-only-workflow-mode](../04.tickets/20261223-050409-ticket-pr-only-workflow-mode/index.md)
- 実装チケット 3：[20261223-050409-ticket-dashboard-html-json-and-pages](../04.tickets/20261223-050409-ticket-dashboard-html-json-and-pages/index.md)
- 実装チケット 4：[20261223-050409-ticket-docs-rebase-index-conflict-guide](../04.tickets/20261223-050409-ticket-docs-rebase-index-conflict-guide/index.md)
