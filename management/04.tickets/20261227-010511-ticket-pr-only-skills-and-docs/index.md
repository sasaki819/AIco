---
id: 20261227-010511-ticket-pr-only-skills-and-docs
title: スキル・AGENTS.md・関連文書を PR 型運用（pr-only）に対応させる
status: done
created: 2026-12-27 01:05:11
updated: 2026-12-29 03:15:39
phase: closing
phase_status: done
branch: feature/20261227-010511-ticket-pr-only-skills-and-docs
parent: null
children: []
discussions:
  - 20261223-034408-discussion-protected-branch-and-team-workflow
adrs:
  - 20261223-050356-adr-pr-only-workflow-and-dashboard-policy
---

# スキル・AGENTS.md・関連文書を PR 型運用（pr-only）に対応させる

## 概要

先行チケット（Part 1）で追加した統合ポリシー `pr-only` を、実際の運用で使えるようにする。  
Part 1 はスクリプトと基盤仕様だけを対応させた。`AGENTS.md` とスキルは今も統合ブランチでの起票や一覧更新を指示しているため、`pr-only` の導入先で手順どおりに進めると、スクリプトに実行を拒否される。

本チケットでは、`AGENTS.md`・スキル・仕様書・ポリシー文書・ユーザーガイドを両方の統合ポリシーに対応させる。既定の `local-update` の手順は変えない。  
議事録で合意した `v0.6.0` の範囲のうち、PR 型運用モードの「スキルと文書の更新」にあたる。

## AC（受け入れ条件）

- [x] `template/AGENTS.md` のブランチ責務と一覧の扱いを、統合ポリシー（`local-update`／`pr-only`）別に記述すること（40 行以内を維持すること）。
- [x] 次の配布スキル 17 件が、両方の統合ポリシーで正しい前提条件・手順・次の案内を示すこと。`pr-only` で拒否される操作（統合ブランチ上での記録作成やマージ後の一覧再生成など）を案内しないこと。
  - チケット：`aico-create-ticket`・`aico-ticket-start`・`aico-ticket-plan`・`aico-ticket-close`・`aico-ticket-cancel`・`aico-ticket-status`・`aico-ticket-pr`
  - レビュー：`aico-review`・`aico-review-fix`・`aico-review-recheck`・`aico-review-triage`（Runbook 実施記録のレビューが、統合ブランチ上での実行を前提にしている）
  - 共有記録・管理：`aico-discuss`・`aico-create-adr`・`aico-create-runbook`・`aico-runbook-run`・`aico-archive`・`aico-doctor`
- [x] `aico-ticket-plan` に、PR の大きさを確認する観点を加えること。
- [x] 仕様書（`docs/03.spec/03.workflow.md`・`docs/03.spec/04.branching.md`・`docs/03.spec/05.agent-config.md`・`docs/03.spec/06.skills.md`）・次のポリシー 5 文書・チケットのテンプレートから、`pr-only` と矛盾する記述をなくすこと。
  - `docs/02.policy/01.core-concepts.md` 5 章：ブランチの責務と共有ファイルの更新制限を、統合ポリシー別の記述にする。
  - `docs/02.policy/02.glossary-and-overview.md` 5.1 節：用語表へ「統合ポリシー」と「管理用ブランチ」を加える。
  - `docs/02.policy/03.information-management.md` 5 章：`pr-only` では一覧とダッシュボードを静的な案内文に固定することを加える。
  - `docs/02.policy/04.process-definition.md` 1 章・2.4 節：議事録とチケットの参照の記録方法を、統合ポリシーに従う文にする。未達成の AC を後続チケットへ引き継ぐ場合の条件を加える。
  - `docs/02.policy/05.branching.md` 3.1 節：作業ブランチの更新範囲に、作業中に生じた後続チケットと ADR の新規作成を例外として加える。
  - `template/management/templates/ticket-index.md`：起票直後の「次に取る行動」を、両方の統合ポリシーで正しい文にする。
- [x] ユーザーガイド（`docs/04.user-guide/`）と同期先の `template/management/01.manual/`（完全一致）に、次の内容を加えること。
  - 統合ポリシーの選び方と、初期設定ウィザードの質問への追加（`01.getting-started.md` Step 2）、`pr-only` で始める場合の導入手順
  - `pr-only` での進め方（作業ブランチは統合ブランチから切って短命にする、1 PR で完結させる、「区切って閉じる」）
  - `pr-only` での `update` 手順と、`local-update` との相互の切替手順
  - `pr-only` で参照を片側だけ `--remove` した場合の制約
  - `README.md` のガイド一覧への、新しいページのリンク
- [x] `local-update` の手順と案内が、本チケットの前後で変わらないこと。ただし、次の 6 点は除く。
  - 「未達成の AC の扱い」と、それを使って区切って閉じる手順を加えること。
  - クロージング中のレビューを終えた後は、`aico-ticket-close` で変更ファイルと DoD を更新してから完了を確定すること。
  - 別のチケットや記録などを扱うためにブランチを切り替える前と、着手済みのチケットを中止して統合ブランチへ移る前に、未コミットの変更をコミットすること。
  - リモートがある場合は、ローカルの統合ブランチを最新にしてから、ブランチの作成・統合ブランチの取り込み・変更ファイルの更新を行うこと。
  - 完了または中止したチケットの `## 現在地` に、統合すると古くなる内容を書かないこと。
  - 作業ブランチを PR / MR で統合する場合は、先に、統合ブランチの未 push のコミットを push すること。
- [x] `pr-only` に設定した模擬リポジトリで、更新後のスキルの手順どおりに起票から完了まで進められることを確認すること。
- [x] 自動テスト（`tests/test_user_guide.py` ほか）を拡充し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・ポリシー／仕様書／ユーザーガイド（`docs/`）・自動テスト（`tests/`）の調査・設計・更新・検証（AIco 本体ルート直下の運営領域は、次版リリース時の自己適用へ委ねる）。`README.md` は、ガイド一覧への 1 行の追加だけを含む（計画レビューで追加。2026-12-27 人間承認）。スクリプトの動作は変更しない。変更が必要だとわかった場合は、作業を止めて人間に確認する。
- **未決事項**：なし。次の 2 点は `aico-ticket-plan` で確定した（`plan.md` 2 節・3 節）。
  - スキルへの書き方（統合ポリシー別の手順を各スキルに書くか、共通部分を `AGENTS.md` にまとめるか）
  - `pr-only` での `aico-create-ticket` と `aico-ticket-start` の分担（作業ブランチの作成と起票を、どちらのスキルで行うか）
- **着手合意**：合意済み（2026-12-27）
  - 着手順：ほかの起票済みチケットより先に進める。`20261223-050409-ticket-docs-rebase-index-conflict-guide` と `20261223-050409-ticket-dashboard-html-json-and-pages` は同じユーザーガイドを変更するため、並行させず順番に進める。
  - `pr-only` での状況の確認先：本チケットでは、記録の原本と PR / MR 一覧を案内する。ダッシュボードの使い方は `20261223-050409-ticket-dashboard-html-json-and-pages` で加える。

## 現在地

- **状況**：完了
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：なし（残した不備と改善の候補は、「関連記録への導線確認」に挙げた既存チケットで扱う）

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `README.md` |
| `M` | `docs/02.policy/01.core-concepts.md` |
| `M` | `docs/02.policy/02.glossary-and-overview.md` |
| `M` | `docs/02.policy/03.information-management.md` |
| `M` | `docs/02.policy/04.process-definition.md` |
| `M` | `docs/02.policy/05.branching.md` |
| `M` | `docs/03.spec/03.workflow.md` |
| `M` | `docs/03.spec/04.branching.md` |
| `M` | `docs/03.spec/05.agent-config.md` |
| `M` | `docs/03.spec/06.skills.md` |
| `M` | `docs/04.user-guide/01.getting-started.md` |
| `M` | `docs/04.user-guide/02.tutorial.md` |
| `M` | `docs/04.user-guide/03.cheatsheet.md` |
| `M` | `docs/04.user-guide/04.user-guide.md` |
| `A` | `docs/04.user-guide/06.pr-only-workflow.md` |
| `M` | `docs/04.user-guide/index.md` |
| `M` | `template/.agents/skills/aico-create-adr/SKILL.md` |
| `M` | `template/.agents/skills/aico-create-ticket/SKILL.md` |
| `M` | `template/.agents/skills/aico-discuss/SKILL.md` |
| `M` | `template/.agents/skills/aico-doctor/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-fix/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-recheck/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-triage/SKILL.md` |
| `M` | `template/.agents/skills/aico-review/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-cancel/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-close/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-plan/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-start/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-status/SKILL.md` |
| `M` | `template/AGENTS.md` |
| `M` | `template/management/01.manual/01.getting-started.md` |
| `M` | `template/management/01.manual/02.tutorial.md` |
| `M` | `template/management/01.manual/03.cheatsheet.md` |
| `M` | `template/management/01.manual/04.user-guide.md` |
| `A` | `template/management/01.manual/06.pr-only-workflow.md` |
| `M` | `template/management/01.manual/index.md` |
| `M` | `template/management/templates/optional-skills/aico-archive.md` |
| `M` | `template/management/templates/optional-skills/aico-create-runbook.md` |
| `M` | `template/management/templates/optional-skills/aico-runbook-run.md` |
| `M` | `template/management/templates/optional-skills/aico-ticket-pr.md` |
| `M` | `template/management/templates/ticket-index.md` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_user_guide.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：クロージング中の指摘を直した後の内容で、照合し直した結果である。
  - AC 1（達成）：`template/AGENTS.md` 1 節に、統合ポリシー別のブランチ責務と一覧の扱いを書いた（全体で 37 行）。両方の説明があることと 40 行以内であることは、`test_template_agents_md_describes_both_policies` で検査する。
  - AC 2（達成）：対象の 17 件（コア 13 件・オプショナル 4 件）をすべて更新した。  
    配布スキル 21 件の全文を `test_skills_state_policy_for_integration_branch_and_index_operations` で検査し、統合ブランチでの実行や一覧の更新を求める文に、統合ポリシーが示されていることを確認した。手順がスクリプトに拒否されないことは、`TestPolicyProcedures` の 41 件と AC 7 のシナリオ確認で確かめた。
  - AC 3（達成）：`aico-ticket-plan` の手順 3 に、1 つの PR / MR として 1 回でレビューできる大きさかを確認し、大きすぎる場合は分割案を示すことを加えた（`pr-only` の場合）。
  - AC 4（達成）：仕様書 4 件・ポリシー 5 文書・`ticket-index.md` を更新し、AC に挙げた箇所がすべて直っていることを差分で確認した。  
    ほかの箇所も、AC 2 と同じ検査の判定を仕様書・ポリシー・ガイドの全文に当てて候補を読み、`pr-only` と矛盾する記述が残っていないことを確かめた。
  - AC 5（達成）：PR 型の進め方を新しいページ `06.pr-only-workflow.md` にまとめ、既存の 5 ページと `README.md` からリンクした。必要な項目があることは `test_pr_only_guide_page_is_linked_and_covers_required_topics` で検査し、`template/management/01.manual/` との完全一致も確認した。
  - AC 6（達成）：`local-update` に必要な前提条件と一覧再生成のコマンドが残っていることは、`test_local_update_prerequisites_and_rebuild_commands_are_kept` で確認した。手順の順序と意味が変わっていないことは、独立した実装レビューの差分照合と、`local-update` のシナリオ確認（起票から統合・一覧再生成まで）で確かめた。  
    例外の 6 点のほかに、次の 4 点が `local-update` に関わる記述も具体的にしている。いずれも人間が承認済みである（`plan.md` の判断ログ）。
    - `aico-ticket-cancel` で、中止理由の記載場所を `## 現在地` と明記し、影響を確認する対象に引き継ぎ元のチケットと実施記録を加えた。
    - `aico-review`・`aico-review-recheck` で、`record_review_run.py` の実行例に必須の引数を補った。
    - `04.branching.md` 4.1 節の `pr-only` へ切り替える手順に、未 push のコミットを先に push することと、統合ブランチが保護されていて push できない場合の移し方を加えた。
    - `aico-ticket-pr` で、差分を取るコマンドに、比較先ブランチから分岐した後の変更だけを比べる範囲（`<比較先ブランチ>...HEAD`）を明記した。
  - AC 7（達成）：スキルだけを読んだ独立ワーカーが、`pr-only` の模擬リポジトリで起票から完了・統合まで進められた。見つかった説明不足を直した後の再確認では、スクリプトの拒否も誤った案内もなかった。再確認で新たに挙がった点は、直すか、直さない理由を記録した（[結果](notes/002-skill-scenario-check.md)）。  
    クロージング中の指摘を受けて加えた手順も、次の流れで確かめた。
    - 作業を並行して進める流れ（両方の統合ポリシー）：別の作業の変更が混ざったコミットはなかった。
    - リモートで統合が進む流れ（両方の統合ポリシー）と、ADR の先行統合で中断した作業を別のワーカーが再開する流れ（`pr-only`）：変更ファイルは実際の差分と一致した。
    - PR を merge commit・squash・rebase で統合する流れ（`pr-only`）と、最後に直した文面を通る流れ（両方の統合ポリシー）：最後まで進み、変更ファイルは実際の差分と一致した。
    - レビュー・修正・再確認を別のワーカーへ委譲する流れ（`pr-only` のチケットと Runbook 実施記録）：あらかじめ入れておいた誤りはすべて見つかり、差し戻しと新しい指摘への対応を経て、完了と統合まで進んだ。
    - 加えた手順の洗い出しと、その後の再確認を受けて直した文面を通る流れ（両方の統合ポリシー、8 件）：最後まで進み、変更ファイルは実際の差分と一致した。
  - AC 8（達成）：自動テストを 157 件から 213 件へ拡充した。Linux（Python 3.14.4）と Windows 11（Python 3.15.2、管理者権限・通常権限）のすべてで全件が通過し、`doctor --strict` は終了コード `0` だった。  
    Windows 11 通常権限のみ、シンボリックリンク作成権限の不足で、既存テスト 11 件の中の 24 か所がスキップになる（管理者権限ではスキップ 0 件）。Windows 側の検証用の写しは削除し、既存の作業ツリーはクリーンである。
  - 独立レビュー：計画 15 件・設計 14 件・実装 4 件・クロージング 29 件の指摘のうち、60 件を採用し、独立した再確認で解消を確かめた（[指摘一覧](review/index.md)）。  
    残る 2 件（[closing-round10-001](review/findings/closing-round10-001-parent-cancel-misreads-in-progress-child.md)・[closing-round10-002](review/findings/closing-round10-002-parent-cancel-misses-uncommitted-children.md)、どちらも minor）は、失われるものがなく後から直せるため、人間が事前に決めた条件に従って見送り、既存チケットで扱う。
- **未検証項目と人の判断結果**：実際の GitHub / GitLab での PR / MR の操作は、検証していない（ローカルのリモートと、PR の統合を模擬するスクリプトで代用した）。人間が受け入れた（2026-12-28）。
- **プロジェクト側設計書・仕様書の更新確認**：更新済み（`docs/03.spec/` の `03`・`04`・`05`・`06` 章、`docs/02.policy/` の `01`〜`05`）。
- **ADR の要否判断**：新規 ADR は不要である。区切って閉じる手順と未達成の AC の扱いは、既存 ADR [20261223-050356-adr-pr-only-workflow-and-dashboard-policy](../../03.adr/20261223-050356-adr-pr-only-workflow-and-dashboard-policy.md) の決定事項 4 の進め方にあたるため、仕様書とポリシーに書いた。  
  設定の名前と値、一覧 5 ファイルを廃止しない理由は、同じ ADR に追補した（`main` の `2d5abaa`）。
- **関連記録への導線確認**：確認済み（議事録・ADR・先行チケット・関連チケットへの相対リンクがあり、`doctor --strict` でリンク切れ 0 件）。  
  本チケットで直していない以前からの不備 6 件・見送った指摘 2 件・改善の候補は、次の既存チケット 3 件で扱う（人間が承認）。以前からの不備と改善の候補は、[002-skill-scenario-check](notes/002-skill-scenario-check.md) に記録した。
  - `20261227-010511-ticket-fix-guard-doctor-update-gaps`：以前からの不備 5 件、見送った指摘 2 件、改善の候補
  - `20261223-050409-ticket-docs-rebase-index-conflict-guide`：統合ブランチを rebase する場合の注意の書き方
  - `20261223-050409-ticket-dashboard-html-json-and-pages`：以前からの不備 1 件（`management/index.md` の冒頭の文）

## 親子チケット・関連

- 議事録：[20261223-034408-discussion-protected-branch-and-team-workflow](../../02.discussions/20261223-034408-discussion-protected-branch-and-team-workflow.md)
- ADR：[20261223-050356-adr-pr-only-workflow-and-dashboard-policy](../../03.adr/20261223-050356-adr-pr-only-workflow-and-dashboard-policy.md)
- 先行チケット（Part 1：スクリプトと基盤仕様）：[20261223-050409-ticket-pr-only-workflow-mode](../20261223-050409-ticket-pr-only-workflow-mode/index.md)（対象範囲の合意内容は [plan.md](../20261223-050409-ticket-pr-only-workflow-mode/plan.md) §1）
- 関連チケット（既存不具合の修正）：[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md)
- 関連チケット（ユーザーガイドを変更）：[20261223-050409-ticket-docs-rebase-index-conflict-guide](../20261223-050409-ticket-docs-rebase-index-conflict-guide/index.md)
- 関連チケット（ダッシュボード）：[20261223-050409-ticket-dashboard-html-json-and-pages](../20261223-050409-ticket-dashboard-html-json-and-pages/index.md)
