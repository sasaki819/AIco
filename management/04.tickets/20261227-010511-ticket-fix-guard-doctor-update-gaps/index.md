---
id: 20261227-010511-ticket-fix-guard-doctor-update-gaps
title: ブランチガード・診断・更新処理などの既存不具合を修正する
status: in-progress
created: 2026-12-27 01:05:11
updated: 2026-12-30 00:36:05
phase: implementation
phase_status: triaging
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

- [ ] 1：`update.py` がブランチ違反で停止したとき、`update.py` が受け付けない引数を案内しないこと。
- [ ] 2：`installer/upgrade.py` のステップ 5 で診断エラーが出たとき、`init.py` と同じ形式で各エラーに修復案内を併記すること。
- [ ] 3：`parent`・`children`・`superseded_by` に自分自身を指定した記録を、どちらの統合ポリシーでも `doctor.py` が `ERROR` として検出すること。
- [ ] 4：frontmatter の構文誤りや UTF-8 でない文字のために読み込めない記録・ノート・`SKILL.md` があっても、`doctor.py` が診断を続けて原因のファイル名を示し、検査していない項目を「正常」と表示しないこと。
- [ ] 5：`integration_branch` が未設定または不正な値のとき、統合ブランチ名を使う変更系スクリプトが、`local-update` の detached HEAD でも実行を拒否すること。
- [ ] 6：`integration_branch` の前後に空白がある設定で `installer/upgrade.py` を実行しても、ファイルを書き換えた後に失敗しないこと。
- [ ] 7：Runbook 実施記録の `followups` に指定できる記録の種別が、仕様書・`update_frontmatter.py`・`_lib/validation.py`・`doctor.py` で一致すること。
- [ ] 8：レビューの指摘を修正するとき、いつコミットするかが `aico-review-fix` からわかること。
- [ ] 9：完了条件を満たさなかった場合の `status` と、レビュー・再確認の後に完了を確定する手順が、`aico-runbook-run` とレビュー系スキルからわかること。
- [ ] 10：`update_frontmatter.py` が、指定していない項目の書式を変えないこと。
- [ ] 11：`local-update` で、作業中のチケットを参照する ADR や子チケットを作っても、チケットの記録が競合しないこと。または、競合の避け方と直し方が、スキルからわかること。
- [ ] 12：統合していない作業ブランチにあるリンクが、アーカイブで切れないこと。または、リンク切れの避け方と直し方が、`aico-archive` からわかること。
- [ ] 13：`pr-only` で親チケットを中止するときに、進行中の子が統合ブランチでは未着手に見えることと、実際の状態の確かめ方（PR / MR 一覧と、子の作業ブランチ）が、`aico-ticket-cancel` からわかること。
- [ ] 14：起票をコミットする前でも、`aico-ticket-cancel` に書かれた方法で、子が見つかること。
- [ ] 15：参照を記録のパスで指定しても、frontmatter には ID だけが書かれること。参照が誤っているときは、どのファイルも変えずに停止すること。
- [ ] 16：`update_frontmatter.py` に記録以外のファイルを指定したとき、更新できない理由とファイル名を示すこと。
- [ ] 17：Runbook 実施記録に未解決のレビュー指摘が残っているとき、`update_frontmatter.py` が `done` への更新を拒否し、`doctor.py` が `ERROR` として検出すること。
- [ ] 18：表の 4 つの場合に、原因とファイル名を示し、案内どおりにすると直ること。
- [ ] 19：`local-update` で、作業中に統合ブランチで作成した記録へリンクするときは、先に統合ブランチを取り込む必要があることが、`aico-ticket-close` からわかること。
- [ ] 20：表の 3 つの場合に、`install.py` が、どのファイルも変えずに、原因とファイル名を示して停止すること。導入済みの場合を除き、案内どおりにすると導入できること。
- [ ] 「改善の候補」のうち、このチケットで行う 6 件を反映すること。
- [ ] 確定した動作に合わせて、仕様書（`docs/03.spec/`）とユーザーガイド（`docs/04.user-guide/`、および同期先の `template/management/01.manual/`）の関連箇所を更新すること。
- [ ] 不具合 1〜20 のそれぞれについて、再発を検出する自動テストを追加し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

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

- **状況**：実装レビューの指摘 12 件（major 2・minor 10）は、独立した再確認ですべて解消した。`install.py` の修正（20）も正しいと確認された。再確認で見つかった新しい指摘 11 件（すべて minor）も、人間がすべて採用して修正し、独立した再確認ですべて解消した。この再確認で、このチケットの変更が原因の新しい指摘が 3 件（すべて minor）見つかった
- **ブロッカー（確認待ち）**：新しい指摘 3 件の採否（人間が決める）
- **次に取る行動**：採用した指摘を直し、独立した再確認を受ける（[plan.md](plan.md) のステップ 6）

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
- 後続チケット（改善の候補から分けた、スクリプトの改善）：[20261229-115736-ticket-warn-stale-base-and-started-tickets](../20261229-115736-ticket-warn-stale-base-and-started-tickets/index.md)
- 後続チケット（改善の候補から分けた、スキルの改善）：[20261229-115736-ticket-fill-skill-procedure-gaps](../20261229-115736-ticket-fill-skill-procedure-gaps/index.md)
- 後続チケット（計画レビューの指摘から分けた、スキルの frontmatter の正確な検査）：[20261229-135147-ticket-bundle-yaml-parser-for-skill-check](../20261229-135147-ticket-bundle-yaml-parser-for-skill-check/index.md)
- 後続チケット（設計中に見つけた不具合から分けた、独自スキルのファイルの同期）：[20261229-161847-ticket-mirror-all-custom-skill-files](../20261229-161847-ticket-mirror-all-custom-skill-files/index.md)
