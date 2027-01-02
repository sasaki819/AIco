---
id: 20261229-115736-ticket-warn-stale-base-and-started-tickets
title: 変更ファイルの更新と状況確認で、古い統合ブランチ・別チケットの混入・着手済みを知らせる
status: open
created: 2026-12-29 11:57:36
updated: 2027-01-02 11:31:12
phase: drafting
phase_status: working
branch: feature/20261229-115736-ticket-warn-stale-base-and-started-tickets
parent: null
children: []
discussions: []
adrs: []
---

# 変更ファイルの更新と状況確認で、古い統合ブランチ・別チケットの混入・着手済みを知らせる

## 概要

作業中に見落としやすい状態を、スクリプトの結果から気づけるようにする。  
[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md) の「改善の候補」から分けた 3 件（1〜3）と、その計画の作成中に見つけた 1 件（4）、実装レビューの再確認で見つけた 1 件（5）、完了時のテスト検証で見つけた環境依存 1 件（6）、および [20261229-115736-ticket-fill-skill-procedure-gaps](../20261229-115736-ticket-fill-skill-procedure-gaps/index.md)（項目 17）から引き継いだ 1 件（7）を扱う。  
発見時の記録は、[plan.md](../20261227-010511-ticket-pr-only-skills-and-docs/plan.md) の判断ログと、[確認結果](../20261227-010511-ticket-pr-only-skills-and-docs/notes/002-skill-scenario-check.md) にある。5 は、2 回目の再確認（2026-12-30）で見つけ、写しで再現した。6 は、同チケットの完了時検証（2026-12-30）で再現した。内容は、次の表に書いた。

| 番号 | 場所 | 今の動作 | 改善の内容 |
| :--- | :--- | :--- | :--- |
| 1 | `update_changed_files.py` | 変更ファイルに別のチケットのフォルダが混ざっていても、何も知らせない。 | 警告する。 |
| 2 | `update_changed_files.py` | ローカルの統合ブランチがリモートより古くても、そのまま比べる。`--base origin/main` は、ブランチが存在しないというエラーになる。 | 古い場合に警告する。`--base origin/main` のような指定も受け付ける。 |
| 3 | `ticket_status.py` | 着手済みのチケットは、作業ブランチ以外では未着手に見える。別の clone では、二重に着手できる。 | 着手済みと気づけるようにする。 |
| 4 | `ticket_status.py` | `aico-manifest.json` に `integration_branch` の項目がないと、「Unexpected error: 'integration_branch'」とだけ表示する。 | 設定の直し方を示す。 |
| 5 | `update_frontmatter.py` | `--remove` で指定した参照が書かれていなくても、「変更なし」と表示して正常終了する。以前の版がパスで書いた参照は、参照先をアーカイブすると、ID でも新しいパスでも外せないが、外れなかったことに気づけない（書かれているとおりのパスを指定すれば外せる）。 | 外す対象がないことを警告する。 |
| 6 | `tests/test_daily_scripts.py`（L7165） | 実行シェルの環境変数に `GIT_EDITOR=false` が立っている環境では、`git -c core.editor=true rebase --continue` が `GIT_EDITOR` に負けて `test_local_update_remaining_conflicts_are_resolved_item_by_item (how='rebase')` が失敗する。 | `GIT_EDITOR=true` を明示指定（または未設定化）し、環境変数に左右されず通るようにする。 |
| 7 | `doctor.py` | 別ブランチがアーカイブ済み記録の元フォルダに新しい下位フォルダ（`artifacts/` 等）のファイルを追加して統合すると、競合にならず元フォルダへ取り残されるが、`doctor.py` が検出しない。 | `archived/` に同名 ID が存在する残存フォルダ（または `index.md` 等のない残骸フォルダ）を検出し、直し方を示す。 |

## AC（受け入れ条件）

- [ ] 1：変更ファイルに、対象以外のチケットのフォルダが含まれるとき、`update_changed_files.py` が警告し、そのフォルダを示すこと。
- [ ] 2：ローカルの統合ブランチが、取得済みのリモート追跡ブランチより古いとき、`update_changed_files.py` が警告すること。`--base` に、`origin/<統合ブランチ>` のようなリモート追跡ブランチも指定できること。
- [ ] 3：統合ブランチの記録では未着手のチケットが、作業ブランチで着手済みのとき、`ticket_status.py` の結果からわかること。
- [ ] 4：`integration_branch` の項目がないとき、`ticket_status.py` が設定の直し方を示すこと。
- [ ] 5：`--remove` で指定した参照が書かれていないとき、`update_frontmatter.py` が、外す対象がないことを警告すること。
- [ ] 6：環境変数 `GIT_EDITOR=false` が設定されたシェルでも、`test_local_update_remaining_conflicts_are_resolved_item_by_item` を含む全テストが通過すること。
- [ ] 7：アーカイブ済み記録の元フォルダに新下位フォルダのファイルが取り残されている場合、`doctor.py` が検出して移設・片付けの案内を示すこと。
- [ ] 確定した動作に合わせて、仕様書（`docs/03.spec/`）・スキル・ユーザーガイド（`docs/04.user-guide/`、および同期先の `template/management/01.manual/`）の関連箇所を更新すること。
- [ ] 7 件それぞれの自動テストを追加・検証し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・仕様書（`docs/03.spec/`）・ユーザーガイド（`docs/04.user-guide/`）・自動テスト（`tests/`）の調査・設計・実装・検証。同じスクリプトと仕様書を変更するため、[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md) を統合した後に着手する。
- **未決事項**：次の点は `aico-ticket-plan` で確定する。
  - 1・2 を警告にとどめるか、更新を止めるか
  - 2・3 で、取得済みの情報だけを調べるか、`git fetch` まで行うか
  - 3 で、着手済みかどうかを何で判定するか（例：チケットの `branch` と同じ名前のブランチを、ローカルとリモート追跡ブランチから探す）
  - 5 で、アーカイブで移動した記録の、以前のパスも、同じ記録の ID とみなすか
  - 7 で、アーカイブ済み元フォルダの残存ファイルを `WARN` と `ERROR` のどちらで検出し、どのカテゴリへ分類するか
- **着手合意**：未合意

## 現在地

- **状況**：起票完了
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：DoR を確認し `aico-ticket-start` で作業ブランチを作成する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

変更されたプロジェクト資産はない。

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：
- **未検証項目と人の判断結果**：なし
- **プロジェクト側設計書・仕様書の更新確認**：未確認（不要時は理由を記載する）
- **ADR の要否判断**：未確認（不要時は理由、作成時は相対リンクを記載する）
- **関連記録への導線確認**：未確認

## 親子チケット・関連

- 関連チケット（発見元。先に統合する）：[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md)
- 関連チケット（同じく分けた、スキルの改善）：[20261229-115736-ticket-fill-skill-procedure-gaps](../20261229-115736-ticket-fill-skill-procedure-gaps/index.md)
