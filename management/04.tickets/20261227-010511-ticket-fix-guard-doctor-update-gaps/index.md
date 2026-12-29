---
id: 20261227-010511-ticket-fix-guard-doctor-update-gaps
title: ブランチガード・診断・更新処理などの既存不具合 14 件を修正する
status: in-progress
created: 2026-12-27 01:05:11
updated: 2026-12-29 11:56:43
phase: planning
phase_status: working
branch: feature/20261227-010511-ticket-fix-guard-doctor-update-gaps
parent: null
children: []
discussions: []
adrs: []
---

# ブランチガード・診断・更新処理などの既存不具合 14 件を修正する

## 概要

ブランチガード・診断・更新処理とスキルにある不具合 14 件を修正する。

- **1〜7**：統合ポリシー `pr-only` の追加より前からの不具合である。先行チケットの計画・実装・レビューで見つけ、対象外として記録した。2026-12-27 に、`main`（`958637c`）の配布原本を使った模擬リポジトリで、すべての再現を確認した。
- **8〜12**：同じく以前からの不具合である。スキルと文書を `pr-only` に対応させる作業（Part 2）で見つけ、対象外として記録した。2026-12-29 までに、対応前の `main`（`2d5abaa`）の配布原本で確認した。
- **13・14**：Part 2 で加えた手順の不具合である。最後の独立した再確認で見つかり、失われるものがなく後から直せるため、見送った（[closing-round10-001](../20261227-010511-ticket-pr-only-skills-and-docs/review/findings/closing-round10-001-parent-cancel-misreads-in-progress-child.md)・[closing-round10-002](../20261227-010511-ticket-pr-only-skills-and-docs/review/findings/closing-round10-002-parent-cancel-misses-uncommitted-children.md)）。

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

### 改善の候補

不具合ではないが、Part 2 の確認で見つかった改善の候補である（発見時の記録は、[plan.md](../20261227-010511-ticket-pr-only-skills-and-docs/plan.md) の判断ログ、[確認結果](../20261227-010511-ticket-pr-only-skills-and-docs/notes/002-skill-scenario-check.md)、[closing-round9-001](../20261227-010511-ticket-pr-only-skills-and-docs/review/findings/closing-round9-001-parent-cancel-cannot-see-children.md) の再確認結果）。このチケットで行うかどうかは、`aico-ticket-plan` で決める。

| 場所 | 候補 |
| :--- | :--- |
| `update_changed_files.py` | 変更ファイルに別のチケットのフォルダが含まれるときに、警告する。 |
| `update_changed_files.py` | ローカルの統合ブランチがリモートより古い場合に、警告する。`--base origin/main` のような指定も受け付ける。 |
| `ticket_status.py` | 着手済みのチケットは、作業ブランチ以外では未着手に見え、別の clone では二重に着手できる。気づけるようにする。 |
| `update_frontmatter.py` | 記録の本文だけを直した場合に、`updated` を更新する方法を示す（frontmatter が変わったときだけ、自動で更新される）。 |
| `aico-ticket-close`（`local-update`） | PR / MR で統合した後は、ローカルの統合ブランチを最新にしてから一覧を再生成し、結果を push することを書く。最新にしないと、一覧が変わらないまま正常終了する。 |
| `aico-ticket-close`（共通） | 区切って閉じるときに、残りを起票済みのチケットへ引き継ぐ場合の手順を書く。 |
| `aico-ticket-status`（`pr-only`） | 完了後に PR / MR で修正を求められたときに、`aico-ticket-close` の手順へたどる案内を加える。 |
| `aico-ticket-cancel`（`local-update`） | 起票を、記録に残さず破棄する手順を書く。 |
| `aico-ticket-cancel`（共通） | 着手済みのチケットを中止するときに、成果物だけを取り消す方法と、AC・`plan.md` の扱いを書く。 |
| `aico-ticket-cancel`（共通） | 親チケットを中止するときに、子も中止するか残すかの目安を書く。`pr-only` では、親子の起票だけがあるブランチを、まとめて破棄してよいかも書く。 |
| `aico-ticket-close`・`aico-ticket-cancel`（`local-update`） | 着手した後に起票した子は、作業ブランチにある親の `children` に載らない。統合ブランチの記録でも子を確かめることを書く。 |
| `aico-discuss`（`pr-only`） | 現在の管理用ブランチが統合済みでないことを確かめる方法を書く。 |
| `aico-discuss`（`pr-only`） | 統合済みのチケットや ADR について後から議事録を作る場合は、参照を議事録の側に書くことを加える。 |
| `aico-ticket-implement`（共通） | 実装の途中でコミットする時期を書く。 |
| `aico-review-recheck`（共通） | 比較基点に何を書くかと、2 回目以降の再確認の結果を追記するか上書きするかを書く。 |
| `tests/test_user_guide.py` | 子を探すコマンドの末尾の `--` と、`06.skills.md` の `aico-ticket-start` にある削除前の確認が抜けた場合も、検出する。 |
| スキルまたはガイド（共通） | 統合した後に手元に残るブランチの片付けを案内するか（いまは、導入先の運用に任せている）。 |
| `aico-create-adr`（`pr-only`） | 作業ブランチに作成済みの ADR を、後から先に統合する場合の手順を書く。 |
| `aico-ticket-close`（`local-update`） | 完了後に PR / MR で修正を求められた場合の手順を書く（いまは `pr-only` の場合だけを書いている）。 |
| `aico-ticket-cancel`（`local-update`） | 着手済みのチケットを中止したときの、`## 変更ファイル` の扱いを書く。 |
| `aico-ticket-status`・`aico-review`（共通） | 「統合ブランチとの差分」を、分岐した後の変更だけを比べる形（`git diff <統合ブランチ>...HEAD`）で明記する。直接比べると、統合ブランチだけにある別の作業の変更が混ざる。 |
| `04.user-guide.md` 5 章 | `git worktree add` の例は、起票した直後に実行すると、作業ブランチがまだないため失敗する。ブランチも作る形（`-b`）に直す。 |

## AC（受け入れ条件）

- [ ] 1：`update.py` がブランチ違反で停止したとき、`update.py` が受け付けない引数を案内しないこと。
- [ ] 2：`installer/upgrade.py` のステップ 5 で診断エラーが出たとき、`init.py` と同じ形式で各エラーに修復案内を併記すること。
- [ ] 3：`parent`・`children`・`superseded_by` に自分自身を指定した記録を、どちらの統合ポリシーでも `doctor.py` が `ERROR` として検出すること。
- [ ] 4：frontmatter の構文誤りや UTF-8 でない文字のために読み込めない記録・ノートがあっても、`doctor.py` が診断を続けて原因のファイル名を示し、検査していない項目を「正常」と表示しないこと。
- [ ] 5：`integration_branch` が未設定または不正な値のとき、変更系スクリプトが `local-update` の detached HEAD でも実行を拒否すること。
- [ ] 6：`integration_branch` の前後に空白がある設定で `installer/upgrade.py` を実行しても、ファイルを書き換えた後に失敗しないこと。
- [ ] 7：Runbook 実施記録の `followups` に指定できる記録の種別が、仕様書・`update_frontmatter.py`・`_lib/validation.py`・`doctor.py` で一致すること。
- [ ] 8：レビューの指摘を修正するとき、いつコミットするかが `aico-review-fix` からわかること。
- [ ] 9：完了条件を満たさなかった場合の `status` と、レビュー・再確認の後に完了を確定する手順が、`aico-runbook-run` とレビュー系スキルからわかること。
- [ ] 10：`update_frontmatter.py` が、指定していない項目の書式を変えないこと。
- [ ] 11：`local-update` で、作業中のチケットを参照する ADR や子チケットを作っても、チケットの記録が競合しないこと。または、競合の避け方と直し方が、スキルからわかること。
- [ ] 12：統合していない作業ブランチにあるリンクが、アーカイブで切れないこと。または、リンク切れの避け方と直し方が、`aico-archive` からわかること。
- [ ] 13：`pr-only` で親チケットを中止するときに、進行中の子が統合ブランチでは未着手に見えることと、実際の状態の確かめ方（PR / MR 一覧と、子の作業ブランチ）が、`aico-ticket-cancel` からわかること。
- [ ] 14：起票をコミットする前でも、`aico-ticket-cancel` に書かれた方法で、子が見つかること。
- [ ] 「改善の候補」のうち、このチケットで行う 6 件を反映すること。
- [ ] 確定した動作に合わせて、仕様書（`docs/03.spec/`）とユーザーガイド（`docs/04.user-guide/`、および同期先の `template/management/01.manual/`）の関連箇所を更新すること。
- [ ] 14 件それぞれの再発を検出する自動テストを追加し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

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

- **状況**：未決事項の 6 点を確定し、計画案を作成した
- **ブロッカー（確認待ち）**：計画の承認
- **次に取る行動**：計画の承認を得て、計画レビューまたは設計へ進む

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
