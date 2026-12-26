---
id: 20261227-010511-ticket-fix-guard-doctor-update-gaps
title: ブランチガード・診断・更新処理の既存不具合 7 件を修正する
status: open
created: 2026-12-27 01:05:11
updated: 2026-12-27 01:05:11
phase: drafting
phase_status: working
branch: feature/20261227-010511-ticket-fix-guard-doctor-update-gaps
parent: null
children: []
discussions: []
adrs: []
---

# ブランチガード・診断・更新処理の既存不具合 7 件を修正する

## 概要

ブランチガード・診断・更新処理にある、統合ポリシー `pr-only` の追加より前からの不具合 7 件を修正する。  
先行チケットの計画・実装・レビューで見つけ、対象外として記録したものである。2026-12-27 に、`main`（`958637c`）の配布原本を使った模擬リポジトリで 7 件すべての再現を確認した。

| 番号 | 場所 | 現在の動作 |
| :--- | :--- | :--- |
| 1 | `update.py` | 統合ブランチ以外で実行すると `--allow-non-integration` の指定を案内するが、`update.py` はこの引数を受け付けず、引数エラーになる。 |
| 2 | `installer/upgrade.py` のステップ 5 | 診断エラーの内容だけを表示し、`doctor.py` が返す修復案内を表示しない。 |
| 3 | `doctor.py` の親子関係の検査 | `parent` と `children` の両方に自分自身を書いた記録を検出しない。`pr-only` では、`parent` だけに書いた場合も検出しない。 |
| 4 | `doctor.py` の一覧鮮度の検査 | frontmatter の構文誤りなどで記録を読み込めないと、一覧鮮度を検査しないまま「一覧鮮度・相対リンク・Markdown構造は正常です」と表示する（読込失敗自体は `ERROR` になる）。 |
| 5 | `_lib/validation.py` の `require_integration_branch()` | `local-update` で `integration_branch` が `null` の場合、detached HEAD では実行を拒否せず、記録を作成できてしまう。 |
| 6 | `installer/upgrade.py` の `_require_upgrade_branch()` | `integration_branch` の前後に空白があっても実行を許可する。その後、空白を除かずに比較する `rebuild_indexes.py` がステップ 4 で失敗し、更新が途中の状態で残る。 |
| 7 | `update_frontmatter.py` の `followups` の検査 | ADR・Runbook・Runbook 実施記録も受け付けるが、仕様書と `_lib/validation.py` が認めるのは議事録とチケットだけである。`doctor.py` は種別を検査しない。 |

## AC（受け入れ条件）

- [ ] 1：`update.py` がブランチ違反で停止したとき、`update.py` が受け付けない引数を案内しないこと。
- [ ] 2：`installer/upgrade.py` のステップ 5 で診断エラーが出たとき、`init.py` と同じ形式で各エラーに修復案内を併記すること。
- [ ] 3：`parent` または `children` に自分自身を指定した記録を、どちらの統合ポリシーでも `doctor.py` が `ERROR` として検出すること。
- [ ] 4：記録を読み込めず一覧鮮度を検査していないとき、`doctor.py` が一覧鮮度を「正常」と表示せず、検査していないことを示すこと。
- [ ] 5：`integration_branch` が未設定または不正な値のとき、変更系スクリプトが `local-update` の detached HEAD でも実行を拒否すること。
- [ ] 6：`integration_branch` の前後に空白がある設定で `installer/upgrade.py` を実行しても、ファイルを書き換えた後に失敗しないこと。
- [ ] 7：Runbook 実施記録の `followups` に指定できる記録の種別が、仕様書・`update_frontmatter.py`・`_lib/validation.py`・`doctor.py` で一致すること。
- [ ] 確定した動作に合わせて、関連する仕様書（`docs/03.spec/02.records-and-templates.md`・`07.scripts.md`・`08.adoption-and-migration.md`）を更新すること。
- [ ] 7 件それぞれの再発を検出する自動テストを追加し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー（`installer/`）・仕様書（`docs/03.spec/`）・自動テスト（`tests/`）の調査・設計・実装・検証（AIco 本体ルート直下の運営領域は、次版リリース時の自己適用へ委ねる）。
- **未決事項**：次の 4 点は `aico-ticket-plan` で確定する。
  - 6 の直し方（前後の空白を不正な値として拒否するか、取り除いて受け入れるか）
  - 7 の許容種別（仕様どおり議事録とチケットに絞るか、`update_frontmatter.py` に合わせて広げるか）と、絞る場合にほかの種別が記録済みの実施記録をどう扱うか
  - 3 とあわせて、`superseded_by` に自分自身を指定した ADR も検出するか（再現確認で、`doctor.py` が検出しないとわかった）
  - 4 とあわせて、UTF-8 でない記録がある場合の動作も直すか（再現確認で、`doctor.py` が原因のファイル名だけを表示して診断全体を中止するとわかった）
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

- 先行チケット（発見元）：[20261223-050409-ticket-pr-only-workflow-mode](../20261223-050409-ticket-pr-only-workflow-mode/index.md)（発見時の記録は [plan.md](../20261223-050409-ticket-pr-only-workflow-mode/plan.md) §1）
- 関連チケット（Part 2：スキル・文書の対応）：[20261227-010511-ticket-pr-only-skills-and-docs](../20261227-010511-ticket-pr-only-skills-and-docs/index.md)
