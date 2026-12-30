---
id: 20261227-010511-ticket-fix-guard-doctor-update-gaps
title: ブランチガード・診断・更新処理などの既存不具合を修正する
status: done
created: 2026-12-27 01:05:11
updated: 2026-12-30 15:46:46
phase: closing
phase_status: done
branch: feature/20261227-010511-ticket-fix-guard-doctor-update-gaps
parent: null
children: []
discussions: []
adrs: []
---

# ブランチガード・診断・更新処理などの既存不具合を修正する

## 概要

ブランチガード・診断・更新処理とスキルにある、次の不具合を修正する。

- **1〜7**：統合ポリシー `pr-only` の追加より前からの不具合である。先行チケットの計画・実装・レビューで見つけ、対象外として記録した。2026-12-27 に、`main`（`958637c`）の配布原本を使った模擬リポジトリで、すべての再現を確認した。
- **8〜12**：同じく以前からの不具合である。スキルと文書を `pr-only` に対応させる作業（Part 2）で見つけ、対象外として記録した。2026-12-29 までに、対応前の `main`（`2d5abaa`）の配布原本で確認した。
- **13・14**：Part 2 で加えた手順の不具合である。最後の独立した再確認で見つかり、失われるものがなく後から直せるため、見送った（[closing-round10-001](../20261227-010511-ticket-pr-only-skills-and-docs/review/findings/closing-round10-001-parent-cancel-misreads-in-progress-child.md)・[closing-round10-002](../20261227-010511-ticket-pr-only-skills-and-docs/review/findings/closing-round10-002-parent-cancel-misses-uncommitted-children.md)）。
- **15 以降**：このチケットの作業中に見つけた不具合である。1〜14 と同じ場所や同じ原因のものを、このチケットに加えた（下の「設計中に見つけた不具合」「実装中に見つけた不具合」）。

| 番号 | 場所 | 現在の動作 |
| :--- | :--- | :--- |
| 1 | `update.py` | 統合ブランチ以外で実行すると `--allow-non-integration` の指定を案内するが、`update.py` はこの引数を受け付けず、引数エラーになる。 |
| 2 | `installer/upgrade.py` のステップ 5 | 診断エラーの内容だけを表示し、`doctor.py` が返す修復案内を表示しない。 |
| 3 | `doctor.py` の親子関係の検査 | `parent` と `children` の両方に自分自身を書いた記録を検出しない。`pr-only` では、`parent` だけに書いた場合も検出しない。 |
| 4 | `doctor.py` の一覧鮮度の検査 | frontmatter の構文誤りなどで記録を読み込めないと、一覧鮮度を検査しないまま「一覧鮮度・相対リンク・Markdown構造は正常です」と表示する（読込失敗自体は `ERROR` になる）。 |
| 5 | `_lib/validation.py` の `require_integration_branch()` | `local-update` で `integration_branch` が `null` の場合、detached HEAD では実行を拒否せず、記録を作成できてしまう。 |
| 6 | `installer/upgrade.py` の `_require_upgrade_branch()` | `integration_branch` の前後に空白があっても実行を許可する。その後、空白を除かずに比較する `rebuild_indexes.py` がステップ 4 で失敗し、更新が途中の状態で残る。 |
| 7 | `update_frontmatter.py` の `followups` の検査 | ADR・Runbook・Runbook 実施記録も受け付けるが、仕様書と `_lib/validation.py` が認めるのは議事録とチケットだけである。`doctor.py` は種別を検査しない。 |
| 8 | `aico-review-fix` | 指摘ファイルに「関連コミット」を記録するよう求めるが、いつコミットするかを書いていない。 |
| 9 | `aico-runbook-run` | 完了条件を満たさなかった場合の `status` と、実施記録のレビュー・再確認の後に `aico-runbook-run` へ戻って完了を確定することを書いていない。 |
| 10 | `update_frontmatter.py` | 指定していない配列の書式も変える（1 行の `discussions: [A, B]` が複数行になり、余分な差分が出る）。 |
| 11 | `aico-create-adr`・`aico-create-ticket` | `local-update` で、作業中のチケットを `--ticket` や `--parent` に指定すると、統合ブランチにあるチケットの記録にも参照を書き戻す。作業ブランチの記録は先に進んでいるため、2 つのブランチをマージするときに、チケットの記録が競合する。 |
| 12 | `aico-archive` | 記録をアーカイブしても、統合していない作業ブランチにあるリンクは書き換わらない。作業ブランチを統合した後に、リンク切れの `ERROR` が出る（両方の統合ポリシー）。 |
| 13 | `aico-ticket-cancel` | `pr-only` で親チケットを中止するとき、別のブランチで進行中の子が、統合ブランチの記録では未着手（`open`）に見える。そのまま子も中止すると、後で子の完了の PR / MR が競合する。 |
| 14 | `aico-ticket-cancel` | `pr-only` で、起票をコミットする前に親チケットを中止すると、書かれた `git grep` では子が見つからない。親だけが中止され、子は `open` のまま残る。 |

### 設計中に見つけた不具合

2026-12-29 に、設計を進める中で見つけ、模擬リポジトリで再現した。直す処理が 3・7・10 と同じ場所にあるため、このチケットで直す。

| 番号 | 場所 | 現在の動作 |
| :--- | :--- | :--- |
| 15 | `update_frontmatter.py`・`create_adr.py`・`create_ticket.py` | 参照（`--ticket`・`--parent`・`--add discussions=` など）に、ID ではなく記録のパスを渡すと、パスがそのまま記録される。多くは書き込んだ後にエラーになり、`followups` と `superseded_by` は成功扱いになる。 |
| 16 | `update_frontmatter.py` | 記録以外で frontmatter のあるファイルを `--file` に指定すると、`Unexpected error: 'other'` としか表示しない。 |

### 実装中に見つけた不具合

2026-12-29 に、実装と、手順どおりに進められるかの確認の中で見つけ、写しで再現した（[002-procedure-walkthrough](notes/002-procedure-walkthrough.md)）。小さな修正で、実装のレビューにまとめられるため、このチケットで直す。

| 番号 | 場所 | 現在の動作 |
| :--- | :--- | :--- |
| 17 | `update_frontmatter.py`・`doctor.py` | Runbook 実施記録は、未解決のレビュー指摘（`open` / `in-progress`）が残っていても `done` にでき、診断も検出しない。チケットでは、どちらも止まる。 |
| 18 | `doctor.py`・`sync_agents.py`・`installer/upgrade.py` | ファイルに問題があるときに、原因を示さないか、案内どおりにしても直らない。<br>・`AGENTS.md` の先頭行が開始マーカーで、BOM が付いている場合：「マーカーがない」と表示する。<br>・`CLAUDE.md` に BOM が付いている場合：「独自記述が含まれている」と表示する。案内どおり `sync_agents.py` を実行しても、同じ理由で止まる。<br>・`AGENTS.md` が UTF-8 でない場合：`upgrade.py` が、ファイル名を示さずに「想定外のエラー」で止まる。<br>・任意スキルの退避原本に異常がある場合：`tools/aico update` での復元を案内するが、多くの場合、更新も同じ理由で止まる。 |
| 19 | `aico-ticket-close` | `local-update` で、作業中に統合ブランチで作成した ADR や子チケットへのリンクを DoD に書くと、統合するまで、作業ブランチの `doctor.py` が `ERROR` になる。避け方が書かれていない。 |
| 20 | `installer/install.py` | 導入先にある `AGENTS.md`・`CLAUDE.md` に問題があるときに、原因を示さないか、導入を続けてしまう。<br>・どちらかが UTF-8 でない場合：ファイル名を示さずに「想定外のエラー」で止まる。<br>・`AGENTS.md` の先頭行が開始マーカーで、BOM が付いている場合：導入済みと判定せず、管理ブロックが 2 つになる。<br>・`CLAUDE.md` に BOM が付いている場合：「独自記述が含まれている」と表示する。 |

### 改善の候補

不具合ではないが、Part 2 の確認で見つかった改善の候補である（発見時の記録は、[plan.md](../20261227-010511-ticket-pr-only-skills-and-docs/plan.md) の判断ログ、[確認結果](../20261227-010511-ticket-pr-only-skills-and-docs/notes/002-skill-scenario-check.md)、[closing-round9-001](../20261227-010511-ticket-pr-only-skills-and-docs/review/findings/closing-round9-001-parent-cancel-cannot-see-children.md) の再確認結果）。  
22 件のうち、次の 6 件をこのチケットで行う。

| 場所 | 候補 |
| :--- | :--- |
| `update_frontmatter.py` | 記録の本文だけを直した場合に、`updated` を更新する方法を示す（frontmatter が変わったときだけ、自動で更新される）。 |
| `aico-ticket-cancel`（共通） | 親チケットを中止するときに、子も中止するか残すかの目安を書く。`pr-only` では、親子の起票だけがあるブランチを、まとめて破棄してよいかも書く。 |
| `aico-ticket-close`・`aico-ticket-cancel`（`local-update`） | 着手した後に起票した子は、作業ブランチにある親の `children` に載らない。統合ブランチの記録でも子を確かめることを書く。 |
| `aico-review-recheck`（共通） | 比較基点に何を書くかと、2 回目以降の再確認の結果を追記するか上書きするかを書く。 |
| `tests/test_user_guide.py` | 子を探すコマンドの末尾の `--` と、`06.skills.md` の `aico-ticket-start` にある削除前の確認が抜けた場合も、検出する。 |
| `04.user-guide.md` 5 章 | `git worktree add` の例は、起票した直後に実行すると、作業ブランチがまだないため失敗する。ブランチも作る形（`-b`）に直す。 |

残りの 16 件は、次の 2 チケットで行う。

- スクリプト 3 件：[20261229-115736-ticket-warn-stale-base-and-started-tickets](../20261229-115736-ticket-warn-stale-base-and-started-tickets/index.md)
- スキル 13 件：[20261229-115736-ticket-fill-skill-procedure-gaps](../20261229-115736-ticket-fill-skill-procedure-gaps/index.md)

## AC（受け入れ条件）

- [x] 1：`update.py` がブランチ違反で停止したとき、`update.py` が受け付けない引数を案内しないこと。
- [x] 2：`installer/upgrade.py` のステップ 5 で診断エラーが出たとき、`init.py` と同じ形式で各エラーに修復案内を併記すること。
- [x] 3：`parent`・`children`・`superseded_by` に自分自身を指定した記録を、どちらの統合ポリシーでも `doctor.py` が `ERROR` として検出すること。
- [x] 4：frontmatter の構文誤りや UTF-8 でない文字のために読み込めない記録・ノート・`SKILL.md` があっても、`doctor.py` が診断を続けて原因のファイル名を示し、検査していない項目を「正常」と表示しないこと。
- [x] 5：`integration_branch` が未設定または不正な値のとき、統合ブランチ名を使う変更系スクリプトが、`local-update` の detached HEAD でも実行を拒否すること。
- [x] 6：`integration_branch` の前後に空白がある設定で `installer/upgrade.py` を実行しても、ファイルを書き換えた後に失敗しないこと。
- [x] 7：Runbook 実施記録の `followups` に指定できる記録の種別が、仕様書・`update_frontmatter.py`・`_lib/validation.py`・`doctor.py` で一致すること。
- [x] 8：レビューの指摘を修正するとき、いつコミットするかが `aico-review-fix` からわかること。
- [x] 9：完了条件を満たさなかった場合の `status` と、レビュー・再確認の後に完了を確定する手順が、`aico-runbook-run` とレビュー系スキルからわかること。
- [x] 10：`update_frontmatter.py` が、指定していない項目の書式を変えないこと。
- [x] 11：`local-update` で、作業中のチケットを参照する ADR や子チケットを作っても、チケットの記録が競合しないこと。または、競合の避け方と直し方が、スキルからわかること。
- [x] 12：統合していない作業ブランチにあるリンクが、アーカイブで切れないこと。または、リンク切れの避け方と直し方が、`aico-archive` からわかること。
- [x] 13：`pr-only` で親チケットを中止するときに、進行中の子が統合ブランチでは未着手に見えることと、実際の状態の確かめ方（PR / MR 一覧と、子の作業ブランチ）が、`aico-ticket-cancel` からわかること。
- [x] 14：起票をコミットする前でも、`aico-ticket-cancel` に書かれた方法で、子が見つかること。
- [x] 15：参照を記録のパスで指定しても、frontmatter には ID だけが書かれること。参照が誤っているときは、どのファイルも変えずに停止すること。
- [x] 16：`update_frontmatter.py` に記録以外のファイルを指定したとき、更新できない理由とファイル名を示すこと。
- [x] 17：Runbook 実施記録に未解決のレビュー指摘が残っているとき、`update_frontmatter.py` が `done` への更新を拒否し、`doctor.py` が `ERROR` として検出すること。
- [x] 18：表の 4 つの場合に、原因とファイル名を示し、案内どおりにすると直ること。
- [x] 19：`local-update` で、作業中に統合ブランチで作成した記録へリンクするときは、先に統合ブランチを取り込む必要があることが、`aico-ticket-close` からわかること。
- [x] 20：表の 3 つの場合に、`install.py` が、どのファイルも変えずに、原因とファイル名を示して停止すること。導入済みの場合を除き、案内どおりにすると導入できること。
- [x] 「改善の候補」のうち、このチケットで行う 6 件を反映すること。
- [x] 確定した動作に合わせて、仕様書（`docs/03.spec/`）とユーザーガイド（`docs/04.user-guide/`、および同期先の `template/management/01.manual/`）の関連箇所を更新すること。
- [x] 不具合 1〜20 のそれぞれについて、再発を検出する自動テストを追加し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー（`installer/`）・仕様書（`docs/03.spec/`）・ユーザーガイド（`docs/04.user-guide/`）・自動テスト（`tests/`）の調査・設計・実装・検証（AIco 本体ルート直下の運営領域は、次版リリース時の自己適用へ委ねる）。
- **未決事項**：次の 6 点は `aico-ticket-plan` で確定する（2026-12-29 に確定した。内容は [plan.md](plan.md) の判断ログ）。
  - 6 の直し方（前後の空白を不正な値として拒否するか、取り除いて受け入れるか）
  - 7 の許容種別（仕様どおり議事録とチケットに絞るか、`update_frontmatter.py` に合わせて広げるか）と、絞る場合にほかの種別が記録済みの実施記録をどう扱うか
  - 3 とあわせて、`superseded_by` に自分自身を指定した ADR も検出するか（再現確認で、`doctor.py` が検出しないとわかった）
  - 4 とあわせて、UTF-8 でない記録がある場合の動作も直すか（再現確認で、`doctor.py` が原因のファイル名だけを表示して診断全体を中止するとわかった）
  - 11 と 12 の直し方（スクリプトの動作を変えるか、スキルに避け方と直し方を書くか）
  - 「改善の候補」の振り分け（14 件と同じ箇所を直すものに絞ってこのチケットで行い、残りは別のチケットに起票する。振り分けは、人間が一覧で確認する）
- **着手合意**：合意済み（2026-12-29）

## 現在地

- **状況**：完了確定（`status: done`・`phase: closing`・`phase_status: done`、人間の完了承認済み）
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：なし（完了済み）

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/02.policy/05.branching.md` |
| `M` | `docs/03.spec/01.directory-and-naming.md` |
| `M` | `docs/03.spec/02.records-and-templates.md` |
| `M` | `docs/03.spec/03.workflow.md` |
| `M` | `docs/03.spec/04.branching.md` |
| `M` | `docs/03.spec/06.skills.md` |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/03.spec/08.adoption-and-migration.md` |
| `M` | `docs/04.user-guide/04.user-guide.md` |
| `M` | `docs/04.user-guide/06.pr-only-workflow.md` |
| `M` | `installer/install.py` |
| `M` | `installer/upgrade.py` |
| `M` | `template/.agents/skills/aico-create-adr/SKILL.md` |
| `M` | `template/.agents/skills/aico-create-ticket/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-fix/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-recheck/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-triage/SKILL.md` |
| `M` | `template/.agents/skills/aico-review/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-cancel/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-close/SKILL.md` |
| `M` | `template/management/01.manual/04.user-guide.md` |
| `M` | `template/management/01.manual/06.pr-only-workflow.md` |
| `M` | `template/management/scripts/_lib/agents_sync.py` |
| `M` | `template/management/scripts/_lib/frontmatter.py` |
| `M` | `template/management/scripts/_lib/fs.py` |
| `M` | `template/management/scripts/_lib/manifest.py` |
| `M` | `template/management/scripts/_lib/references.py` |
| `M` | `template/management/scripts/_lib/validation.py` |
| `M` | `template/management/scripts/create_adr.py` |
| `M` | `template/management/scripts/create_discussion.py` |
| `M` | `template/management/scripts/create_ticket.py` |
| `M` | `template/management/scripts/doctor.py` |
| `M` | `template/management/scripts/sync_agents.py` |
| `M` | `template/management/scripts/update.py` |
| `M` | `template/management/scripts/update_changed_files.py` |
| `M` | `template/management/scripts/update_frontmatter.py` |
| `M` | `template/management/templates/optional-skills/aico-archive.md` |
| `M` | `template/management/templates/optional-skills/aico-create-runbook.md` |
| `M` | `template/management/templates/optional-skills/aico-runbook-run.md` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lib.py` |
| `M` | `tests/test_lifecycle.py` |
| `M` | `tests/test_user_guide.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：すべて達成した。根拠は、次の自動テストと確認である。

  | AC | 根拠 |
  | :--- | :--- |
  | 1 | `TestIntegrationPolicyGuards`・`test_upgrade_local_update_guards_and_fills_legacy_manifest`：受け付けない引数を案内しない。 |
  | 2 | `test_upgrade_shows_doctor_errors_in_the_same_form_as_init`：`init.py` と `upgrade.py` の表示が一致する。 |
  | 3 | `TestDoctorSelfReferences`：自己参照の 3 項目を両方の統合ポリシーで検出し、案内したコマンドで直せる。 |
  | 4 | `TestDoctorUnreadableFiles`：ファイルの種類ごとに壊しても（スキルの本文ではない `SKILL.md` を含む）、原因のファイルを示して診断を続け、検査していない項目を「正常」と表示しない。 |
  | 5 | `TestInvalidIntegrationBranch`：不正な値のそれぞれで、統合ブランチ・作業ブランチ・detached HEAD のどこでも停止する。 |
  | 6 | `test_upgrade_rejects_unusable_integration_branch`：書き換える前に停止し、案内したコマンドで直すと更新できる。 |
  | 7 | `test_followups_kinds_agree_between_update_and_doctor`・`TestReferences`：記録の種別ごとに判定が一致する。 |
  | 8・9・13・19 | `test_rules_repeated_in_several_documents_agree`・`test_runbook_completion_table_matches_spec`：決まりが、スキルと仕様書に書かれている。 |
  | 10 | `test_only_changed_items_are_rewritten`・`TestRewriteFrontmatter`：既存の記録を更新するすべての処理で、変わった項目の行だけが変わる。 |
  | 11 | `test_local_update_*_ticket_in_progress_does_not_conflict` の 4 件：merge・squash・rebase で競合しない。残る競合は、書いた直し方で解消できる（`test_local_update_remaining_conflicts_are_resolved_item_by_item`・`test_pr_only_conflicts_when_taking_in_integration_branch_are_resolved`）。 |
  | 12 | `test_local_update_archive_with_unmerged_references`・`test_pr_only_archive_with_unmerged_references`・`test_local_update_cancel_is_reflected_without_broken_links_or_lost_references`：書いた手順でリンクが切れず、切れた場合も書いた直し方で直る。 |
  | 14 | `test_pr_only_children_are_found_by_both_commands`・`test_local_update_child_created_after_start_is_found_on_integration_branch`：書いたコマンドで子が見つかる。 |
  | 15 | `test_paths_are_recorded_as_ids`・`test_missing_references_stop_only_new_values`・`test_other_scripts_stop_and_name_the_file`：パスを渡しても ID だけが書かれる。誤った参照では、どのファイルも変わらない。 |
  | 16 | `test_files_other_than_records_are_rejected`：理由とファイル名を示して停止する。 |
  | 17 | `TestDoneWithUnresolvedFindings`：チケットと Runbook 実施記録を同じ扱いにする。 |
  | 18 | `test_bom_is_named_only_where_it_matters_and_is_repaired_as_guided`・`test_upgrade_names_the_cause_and_the_fix_of_unusable_agents_md`・`test_upgrade_stops_before_writing_if_claude_md_cannot_be_replaced`・`test_broken_optional_skill_originals_are_repaired_as_guided`：原因を示し、案内どおりにすると直る。 |
  | 20 | `test_install_names_the_cause_and_the_fix_of_unusable_context_files`：どのファイルも変えずに停止し、案内どおりにすると導入できる（導入済みの場合は `tools/aico update` を案内する）。 |
  | 改善の候補 6 件 | 反映した。`--set updated=now` は `test_updated_is_refreshed_on_its_own`、子の扱い・比較基点・再確認の追記・worktree の例は、`tests/test_user_guide.py` の検査で確かめた。 |
  | 文書の更新 | 仕様書 7 件・方針 1 件・ガイド 2 件を更新し、ガイドの同期先と一致することを確かめた。リンクと節の参照の誤りはない。 |
  | 自動テスト・診断 | コミット `a7cacf2` に対し、Linux（`Python 3.14.4`、`env -u GIT_EDITOR` で 262 件全通過・失敗 0・スキップ 0、`uv run management/scripts/doctor.py --strict` `OK=9, WARN=0, ERROR=0`）、Windows 11 管理者権限（`Python 3.15.2`、262 件全通過・失敗 0・スキップ 0、`tools\aico.bat doctor --strict` `OK=9, WARN=0, ERROR=0`）、Windows 11 通常権限（`gsudo -i Medium`、262 件中失敗 0・symlink 関連 12 件スキップ、`tools\aico.bat doctor --strict` `OK=9, WARN=0, ERROR=0`）を確認済み。Windows 検証用一時物 7 件削除・`C:\Users\sasaki\data\aico` クリーン確認済み。なお実行環境変数に `GIT_EDITOR=false` が立っている場合、`tests/test_daily_scripts.py:7165` の `git -c core.editor=true rebase --continue` が `GIT_EDITOR` に負けて 1 件失敗する環境依存がある（製品不具合ではない）。 |
  | 手順確認 | 模擬リポジトリによる 1 回目（A〜D）・2 回目（E〜G）・3 回目（H〜L・`a7cacf2` 対象・`verify3.py` 機械照合合格）の全 12 流れが完走し、最終 `doctor.py --strict` はすべて `OK=9, WARN=0, ERROR=0`（[002-procedure-walkthrough](notes/002-procedure-walkthrough.md)）。 |
  | 独立レビュー | 計画レビュー 14 件・実装レビュー round1（12 件）・round2（11 件）・round3（3 件）の計 40 件すべて独立再確認で解消（`done`）、新規指摘 0 件（[review/index.md](review/index.md)）。 |
- **未検証項目と人の判断結果**：2026-12-30 に人間が完了を承認し、以下を受け入れ・引き継ぎとして確定した。
  - 実際の GitHub / GitLab 上での PR / MR 操作（ローカル bare リポジトリ＋別 clone での代用で受け入れて完了）。
  - 実行環境変数に `GIT_EDITOR=false` がある場合の `tests/test_daily_scripts.py:7165` 環境依存（受け入れて完了し、[20261229-115736-ticket-warn-stale-base-and-started-tickets](../20261229-115736-ticket-warn-stale-base-and-started-tickets/index.md) へ引き継ぎ）。
  - 流れ H〜L の手順確認で挙がった細かな案内改善の気づき（受け入れて完了し、[20261229-115736-ticket-fill-skill-procedure-gaps](../20261229-115736-ticket-fill-skill-procedure-gaps/index.md) へ引き継ぎ）。
- **プロジェクト側設計書・仕様書の更新確認**：更新済み（`docs/03.spec/` の `01`〜`04`・`06`〜`08` 章、`docs/02.policy/05.branching.md`、`docs/04.user-guide/` の `04`・`06` および同期先 `template/management/01.manual/`）。
- **ADR の要否判断**：新規の ADR は不要である。どれも既存の仕様に合わせる修正か手順の補いであり、複数の作業に影響する新しい設計判断はない。決めた点と理由は、[plan.md](plan.md) の判断ログに記録した。
- **関連記録への導線確認**：確認済み（本チケット `## 親子チケット・関連` の先行・関連・後続チケット 6 件、ノート 2 件、レビュー記録への相対リンクすべて実在し、`doctor.py --strict` でリンク切れ 0 件）。

## 親子チケット・関連

- 先行チケット（発見元）：[20261223-050409-ticket-pr-only-workflow-mode](../20261223-050409-ticket-pr-only-workflow-mode/index.md)（発見時の記録は [plan.md](../20261223-050409-ticket-pr-only-workflow-mode/plan.md) §1）
- 関連チケット（Part 2：スキル・文書の対応）：[20261227-010511-ticket-pr-only-skills-and-docs](../20261227-010511-ticket-pr-only-skills-and-docs/index.md)
- 後続チケット（改善の候補から分けた、スクリプトの改善）：[20261229-115736-ticket-warn-stale-base-and-started-tickets](../20261229-115736-ticket-warn-stale-base-and-started-tickets/index.md)
- 後続チケット（改善の候補から分けた、スキルの改善）：[20261229-115736-ticket-fill-skill-procedure-gaps](../20261229-115736-ticket-fill-skill-procedure-gaps/index.md)
- 後続チケット（計画レビューの指摘から分けた、スキルの frontmatter の正確な検査）：[20261229-135147-ticket-bundle-yaml-parser-for-skill-check](../20261229-135147-ticket-bundle-yaml-parser-for-skill-check/index.md)
- 後続チケット（設計中に見つけた不具合から分けた、独自スキルのファイルの同期）：[20261229-161847-ticket-mirror-all-custom-skill-files](../20261229-161847-ticket-mirror-all-custom-skill-files/index.md)
