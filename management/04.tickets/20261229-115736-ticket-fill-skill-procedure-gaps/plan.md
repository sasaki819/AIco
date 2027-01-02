# 作業計画

## 合意した仕様

スキル `aico-write-markdown` を適用して記述を整えた作業計画である。  
チケット [index.md](index.md) の 21 件および調査メモ [001-gap-analysis.md](notes/001-gap-analysis.md) にもとづき、以下を仕様とする（スクリプトの動作・`docs/02.policy/`・ルート運営領域は変更しない）。

### 1. DoR 未決事項 4 点の確定仕様（2027-01-01 人間合意済み）

- **#4（`aico-ticket-cancel`・`local-update` の起票破棄）**：未着手かつ統合ブランチへ未コミットの起票のみ記録を残さず破棄可とし、統合ブランチへコミット済みの起票は `status: cancelled` で中止記録を残す。
  - **復元対象**：未追跡のチケットフォルダに加えて、`--followup-from` で追記された `followups`、`--parent`・`--discussion`・`--adr` で双方向書き戻しされた相手側既存記録（frontmatter および議事録・ADR の `updated`）、および一覧ファイルとする。
  - **具体手順**：①未追跡のチケットフォルダを削除し、②`git diff` で他作業の未コミット変更が混在していないか確認したうえで、③混在がなければ追跡済みの相手側記録・`followups`・一覧ファイルを復元する（他作業の未コミット変更がある場合は手動で該当追記のみ戻し、一覧は `rebuild_indexes.py` を使う場合のみトップレベル番号付き手順制約に従い再生成する）。
- **#10（`aico-ticket-implement` の途中コミット）**：必須とせず目安にとどめる（クロージングでまとめてコミット可とする）。
  - 区切りのよい検証後にコミットする場合は、検証を終えてから人間の了承を得る。
  - 別作業へ移る場合は `AGENTS.md` に従う（検証途中でも人間の了承を得てコミット可）。
- **#13（統合後のローカルブランチ片付け）**：方針は「導入先の運用に任せる」を維持しつつ、ユーザーガイド（`04.user-guide.md`・`06.pr-only-workflow.md`）・`04.branching.md` および `aico-ticket-close`・`aico-ticket-cancel` の報告形式補足で、人間の判断による任意削除コマンド例（merge 統合は `git branch -d <ブランチ>`、squash / rebase 統合は統合完了を確認したうえで `git branch -D <ブランチ>`）を案内する。
- **#17（`aico-archive`・元フォルダへの新下位フォルダ取り残し）**：本チケットでは `template/management/templates/optional-skills/aico-archive.md` の「先にアーカイブした場合の直し方」に手動の直し方を追記し、根本対策となる `doctor.py` 自動検出は別チケット [20261229-115736-ticket-warn-stale-base-and-started-tickets](../20261229-115736-ticket-warn-stale-base-and-started-tickets/index.md) へ引き継ぐ（作業ブランチ上で他チケットの記録は編集せず、統合ブランチ側で別途反映する）。
  - **種別ごとの移動先パス**：議事録は `02.discussions/archived/<議事録>.md`、ADR は `03.adr/archived/<ADR>.md`、チケットは `04.tickets/archived/<チケットID>/`、Runbook 手順書は `05.runbooks/archived/<runbook>/`、Runbook 実施記録は `05.runbooks/<runbook>/records/archived/<実施記録>/` とする。
  - **補正と確認タイミング**：`notes/` 等の管理対象 `.md` を移動する際はリンク先に `../` を 1 つ加えて補正し、未統合ブランチ確認時やマージ直後に元フォルダが残存していないか確認する旨を追記する。

### 2. 対象別の補完仕様（全 21 件）

- **`aico-ticket-close`（#1・#2・#3・#13・#19・#20）**：
  - #1（`local-update`）：PR / MR 統合後は統合ブランチを `git pull --ff-only` で最新化してから一覧を再生成し、リモート運用時はコミット後の push を案内する。
  - #2（共通）：途中で区切って閉じるとき、既存の起票済みチケットへ引き継ぐ場合は新規起票を省略し本チケット側へリンクのみ記録する（作業ブランチ上で引き継ぎ先チケットの記録を編集しない）。
  - #3（`local-update` 拡張）：完了後に PR / MR で修正を求められた場合の手順から `pr-only` 限定を外し、`local-update` で PR / MR 統合する場合の統合前修正にも適用する（統合後のみ `local-update` の一覧再生成手順へ進む）。
  - #19（`pr-only`）：取り込みで成果物が競合したときは解消前に仕様判断を人間へ確認し、既存仕様・AC の範囲内なら `status: done` のまま取り込みコミット・検証やり直し・変更ファイルと DoD 更新・再承認コミットを行い、仕様・AC 自体が変わる場合は `--force` で `closing / working` へ戻して「4. 完了後に PR / MR で修正を求められた場合」と同様に `plan.md`・AC 更新・取り込みコミット・検証・修正・再確認・完了確定し直しへ接続する旨を明記し、取り込みコミット前のリンク切れ扱いの説明を読みやすく整える。
  - #20（共通）：手動リンク修正時は `archive_record.py` と同様に `updated` を変更しない旨を明記する。
- **`aico-ticket-cancel`（#4・#5・#6・#13・#18・#20）**：
  - #4（`local-update`）：第 1 節の確定仕様に従い、未着手かつ未コミット起票の破棄対象・具体復元手順とコミット済み時の中止記録方針を追記する（既存の `pr-only` 破棄順序および完了条件記述は維持する）。
  - #5（共通）：未達成 AC・`plan.md` 未完了ステップは `[ ]` のまま残すこと、`pr-only` の分岐点復元手順（`git merge-base <統合ブランチ> HEAD`・`git checkout <分岐点> -- <パス>`・新規成果物の `git rm`・リネーム時は旧パス復元＋新パス `git rm`・残さない成果物リンク削除・`update_changed_files.py`・コミット）、および `local-update` の記録のみ取り込み手順（作業ブランチで中止記録をコミット→統合ブランチへ切替→`git checkout <作業ブランチ> -- <管理ルート>/04.tickets/<チケットID>`→コミット）を明記する。  
    あわせて `git merge-base` を使う理由（統合ブランチ最新ではなく分岐時点へ戻すため）と統合ブランチ取り込み済み時の注意（取り込み時点へ移動するため取り込み前変更の戻し方を意識する点）を補足する。
  - #6（`local-update`）：適用条件を「成果物を残さず記録のみ取り込んでコミットした場合」に限定し（一部成果物を残す場合は作業ブランチ側で統合前に `update_changed_files.py` を更新する旨を対比明記）、他作業の未コミット変更・未追跡ファイルがないクリーンな作業ツリー（または `--committed-only` 指定）を前提として、`local-update` 統合ブランチ側手順 2（`rebuild_indexes.py`）より前に `update_changed_files.py --ticket <チケットID> --json` を実行し、手順 1・2 の変更とまとめてコミットする順序を追記する。
  - #13（共通）：報告形式補足に統合完了確認後の任意削除例（インラインコード表記）を案内する（`06.skills.md` の `#### \`aico-ticket-cancel\`` 節には `git branch` を書かず `04.branching.md` 参照のみにする）。
  - #18（`pr-only`）：取り込み前のコミット時点を明示し、記録本文（`## 親子チケット・関連` 等）が競合した場合は統合ブランチ側の `archived/` 反映と作業ブランチ側の中止記述の双方を残して解消する方針を追記する。
  - #20（共通）：手動リンク修正時に `updated` を変更しない旨を整合させる。
- **`aico-discuss`（#7・#8・#15）**：
  - #7（`pr-only`）：現在の管理用ブランチが統合済みでないことを PR / MR 一覧や最新化した統合ブランチの記録で確認し、統合済みなら使い回さず作り直す旨を追記する。
  - #8（`pr-only`）：統合済みのチケット・ADR について後から議事録を作る場合は既存記録を変更せず、議事録側へ `--add tickets=<ID>` / `--add adrs=<ID>` と本文リンクを記録する旨を追記する（`06.pr-only-workflow.md:323-324` にも具体例を追記する）。
  - #15（`local-update`）：既存チケット・ADR へ関連付ける `update_frontmatter.py --file <議事録のパス> --add tickets=<チケットID> --json`（および `adrs=<ADR_ID>`）を追記し、スクリプトが相手側へ自動書き戻しする（チケットの `updated` は不変、ADR は更新、本文リンクは手動追記、作業中チケットとの競合時は `aico-ticket-close` 参照）旨を正確に明記する。
- **`aico-ticket-status`・`aico-review`（#9・#12・#21）**：
  - #9（`pr-only`・`local-update` PR 整合）：完了後の統合前 PR / MR で修正を求められた場合は `aico-ticket-close` の修正対応手順へ進む案内を追記する。
  - #12（共通）：`aico-ticket-status`・`aico-review` の「統合ブランチとの差分」を分岐後の変更比較（`git diff <統合ブランチ>...HEAD`、未コミット差分も含めて確認）で明記する。
  - #21（`local-update`）：統合ブランチ上から照会して古い記録から `open`（`aico-ticket-start`）と出た場合、対応する作業ブランチがあれば実態を確認し、`done` / `cancelled` なら統合・一覧再生成（`in-progress` なら作業ブランチでの再開）へ読み替える案内を追記する。
    - 確認には `git show <作業ブランチ>:<管理ルート>/04.tickets/<チケットID>/index.md` 等や作業ブランチ上の確認を用い、前置き文「リモートがある場合は、先に `git fetch` する。」は `tests/test_user_guide.py:1405-1407` の `before_search` 制約に合わせて行頭 `- ` または句点 `。` の直後に独立文として配置する。
- **`aico-ticket-implement`・`aico-create-adr`（#10・#11）**：
  - #10（共通）：第 1 節の確定仕様に従い、2 文を分けて途中コミットの目安を明記する。
  - #11（`pr-only`）：作業ブランチに作成済みの ADR を後から管理用ブランチへ移して先行統合する手順を、ID・本文を失わない安全順序へ改訂する。
    - ① 作業ブランチで `plan.md` に後追いステップ（件名・`aico-create-adr` 明記）を追記し、ADR を含め一時コミット（または退避）する。
    - ② 最新統合ブランチから管理用ブランチを作成し `git checkout <作業ブランチ> -- <ADRパス>`（または退避から配置）する。
    - ③ 管理用ブランチ側で frontmatter `tickets` だけでなく本文 `## 関連` の未マージチケット・未マージ議事録・同ブランチ作成別 ADR への相対リンクも除去し、作業ブランチで `--supersedes` 済みだった場合は旧 ADR への `--supersedes` を管理用ブランチ側でやり直して `doctor.py` 確認後に PR / MR 統合する。
    - ④ 作業ブランチ側では ADR 本体（`git rm`、未追跡なら削除）・旧 ADR への `--supersedes` 変更・`index.md`／`plan.md`／`notes/` からの未統合 ADR 参照を除去してコミットする。
    - ⑤ 先行統合された最新統合ブランチを取り込み、`adrs` と本文リンクを記録して `plan.md` ステップを `[x]` 化する。
- **`aico-archive`（#14・#17・#20）**：
  - #14（共通）：アーカイブ・一覧更新・`doctor.py` 確認後に変更をコミットする手順（`local-update` は統合ブランチでコミット・必要に応じ push、`pr-only` は管理用ブランチでコミットし取り込み確認を経て PR / MR 統合）を明記する。
  - #17（共通）：第 1 節の確定仕様に従い、種別ごとの移動先パス・管理対象 `.md` の `../` 補正・確認タイミングを含めた手動の直し方を追記する。
  - #20（共通）：`aico-archive.md:37` の既存「統合ブランチ上で統合済みか確認」と流れ K の「未統合ブランチ上のチケット自体が `done` か作業中か確認する `git show <ブランチ>:<管理ルート>/04.tickets/<チケットID>/index.md`」の 2 用途を明確に分離し、手動リンク修正時に `updated` を変えない旨を追記する。
- **`template/AGENTS.md`（#16）**：
  - L16（`head+5` 行）の「リモートだけにあるコミットがなければ、そのまま進める」の連続文字列を崩さず前後へ括弧書き（または先行文）で `git log <統合ブランチ>..origin/<統合ブランチ>` を追記し、現行 37 行および固定行オフセット制約を維持する。

### 3. 仕様書・ガイド同期とテスト制約への対応方針

- `docs/03.spec/`（`03.workflow.md`・`04.branching.md`・`06.skills.md`・`07.scripts.md`）および `docs/04.user-guide/`（`02.tutorial.md`・`04.user-guide.md`・`06.pr-only-workflow.md`、同期先 `template/management/01.manual/` とバイト完全一致）を上記 21 件と整合させる。
- `#3` の節配置方針：`docs/03.spec/04.branching.md` では `### 3.2` 配下の `#### 完了後に PR / MR で修正を求められた場合`（L157-167）を共通節 `### 3.4. 完了後に PR / MR で修正を求められた場合` へ切り出し、`3.1`（`local-update` で PR / MR 統合する場合の参照）・`3.2` から参照して `SHARED_RULES`（L141, L521, L522, L528）の見出し参照を同期更新する。
- 既存テスト制約（詳細は [001-gap-analysis.md](notes/001-gap-analysis.md) §3）への対処：
  - **`#13` の `06.skills.md` 抽出**（`tests/test_user_guide.py:1636-1638`）：`test_search_commands_in_skills_match_spec` が `06.skills.md` の `#### \`aico-ticket-cancel\`` 節から `` `(git (?:grep|branch|diff) [^`]+)` `` を抽出して照合するため、同節へ `git branch` を書かず `04.branching.md` 参照のみにする。
  - **`#4`・`#5` の `_written_git_commands`**（`tests/test_daily_scripts.py:6846-6852`・`tests/test_user_guide.py:1633-1635`）：`bash` ブロック内の `git ` 行を固定照合するため、新規の Git コマンドは本文のインラインコード表記へ限定する。
  - **`#16` の `AGENTS.md` 連続文言**（`tests/test_user_guide.py:181-185, 1278-1285`）：「リモートだけにあるコミットがなければ、そのまま進める」の語句間へ挿入せず、前後へ追記して L16（`head+5`）1 行内・全 37 行を維持する。
  - **`#12` の `POLICY_NEUTRAL_PHRASES`**（`tests/test_user_guide.py:41-45`）：`` `git diff <統合ブランチ>...HEAD` `` 内の `<統合ブランチ>` を許容するため、3 点ドット `git diff` 表現パターンを追加する。
  - **`#20` の `aico-archive.md:37` 固定文言**（`tests/test_user_guide.py:53, 447`）：既存「統合ブランチにある、そのブランチのチケットの `status`（`done` / `cancelled`）か、PR / MR 一覧で確かめる」を維持し、未統合ブランチ自身の完了確認を別文追記する。
  - **`#19` の `SHARED_RULES` 同期**（`tests/test_user_guide.py:421-429`）：成果物競合時の仕様判断確認・`--force` 分岐追加に合わせて L423・L426 の正規表現を同期更新する。
  - **`#18` の `SHARED_RULES`・手順 5 参照**（`tests/test_user_guide.py:484, 537, 542, 547, 1640-1689`［L1670］）：`aico-ticket-cancel` の `pr-only` 箇条書き 5 スペースインデント（` {5}- `）・先行文言・`aico-ticket-close` 手順 5 参照を保持・同期する。
  - **`#4` の `pr-only` 破棄手順・完了条件**（`tests/test_user_guide.py:1756-1797`）：`test_pr_only_start_split_and_discard_rules_are_stated` の `aico-ticket-cancel` `### 1. 中止確定` 順序および `## 完了条件と状態更新` 破棄文言を保持した位置へ `local-update` 起票破棄を追記する。
  - **その他既存制約**：`test_local_update_prerequisites_and_rebuild_commands_are_kept`（`L1342-1376`、`rebuild_indexes.py` 言及はトップレベル `\d+\. ` 限定・実行例 1 回固定）、`test_integration_branch_is_updated_only_by_commands_that_stop_on_divergence`（`L1400-1425`、`git reset --hard` 禁止、`git fetch` 前置きは許容定型文使用）、`test_skill_command_examples_include_required_options`（`L906-928`）。

## ステップ一覧

- [x] 1. 配布原本（コアスキル 7 本・`optional-skills/aico-archive.md`・`template/AGENTS.md`）へ全 21 件の手順・案内を反映する
- [x] 2. 仕様書（`docs/03.spec/{03,04,06,07}*.md`）およびユーザーガイド（`docs/04.user-guide/`・同期先 `template/management/01.manual/` バイト一致）を全 21 件と整合更新する
- [x] 3. `tests/test_user_guide.py` へ既存整合テストの同期更新と 21 件の抜け検出テスト（AC 4：[001-gap-analysis.md](notes/001-gap-analysis.md) §4 の割当に従う）を追加する
- [x] 4. `tests/test_daily_scripts.py`（`TestPolicyProcedures`）へ補った手順の模擬リポジトリ検証テスト（AC 3：[001-gap-analysis.md](notes/001-gap-analysis.md) §4 の割当に従う）を追加する
- [x] 5. 独立レビューおよび Linux・Windows 11（管理者／通常権限）での全自動テスト通過と `tools/aico doctor --strict` 通過を確認する

## 検証方針

21 件ごとの AC 3（検証シナリオ・分岐／対象外理由）および AC 4（担当テスト関数・検証対象文書・`SHARED_RULES` 登録有無）の完全対応表は [001-gap-analysis.md](notes/001-gap-analysis.md) §4 に定義する。

- **文書整合・抜け検出テスト（AC 1・2・4）**：`tests/test_user_guide.py` でガイド／マニュアル 7 ファイルのバイト完全一致、`template/AGENTS.md` 40 行上限・行オフセット、`FORBIDDEN_TERMS` 不使用、箇条書き `- ` 統一、ソフト改行禁止、必須オプション、既存制約テスト同期（`SHARED_RULES`・`POLICY_NEUTRAL_PHRASES`・`test_ticket_close_states_unmet_ac_partial_close_and_rework_steps`・`test_template_agents_md_describes_both_policies`）、および新規 `test_procedure_gap_guidance_is_stated` による全 21 件（`#1`〜`#21`）の抜け検出を確認する。
- **模擬リポジトリ手順検証（AC 3）**：`tests/test_daily_scripts.py`（`TestPolicyProcedures`）に、`#1`〜`#8`・`#11`〜`#21`（計 19 件）の実際の Git リポジトリ・bare リモート・複数 clone 上の再現テストを追加して `doctor --strict` 通過を確認する（`#13` は merge・squash・rebase 各方式での `git branch -d` / `-D`、`#17` は元フォルダ残存の手動移設＋`../` 補正＋`doctor --strict`、`#19` は既存仕様内／仕様変更の 2 分岐、`#20` は未統合ブランチ `status` 確認と `updated` 非変更、`#21` は `local-update` 統合ブランチ照会からの読み替えを含む）。  
  `#9`（既存コマンドへの状態案内文追加で新規操作手順は `#3` で検証）および `#10`（任意運用の途中コミット時期目安で状態遷移操作なし）は模擬リポジトリ検証の対象外とし、AC 4 で文書表記を検証する。
- **全環境実行確認（AC 4）**：Linux および Windows 11（管理者権限・`gsudo -i Medium` 通常権限）で `python3 -m unittest discover -s tests -v` 全件通過および `./tools/aico doctor --strict` 通過を確認する。
- **独立レビュー**：計画・実装の各節目で独立コンテキストの `worker-high` によるレビューおよび再確認を実施する。

## 判断ログ

- **未決事項 4 点の確定（2027-01-01）**：人間承認により、#4 は未着手・未コミットのみ破棄可（コミット済みは `cancelled`）、#10 は目安、#13 は導入先委任＋ガイド／報告形式補足での任意案内、#17 は `aico-archive` 手動直し方追記＋`doctor.py` 自動検出の別チケット引き継ぎ（作業ブランチ上では他チケットを編集せず統合ブランチ側で別途反映）に確定した。
- **`#16` の `git fetch` 追加不要確認（2027-01-01）**：`git fetch origin main:main` が non-fast-forward 失敗した場合でも `refs/remotes/origin/main` が更新されることを実測確認したため、`template/AGENTS.md` L16 には `git log <統合ブランチ>..origin/<統合ブランチ>` のみを 1 行内で追記する。
- **`docs/02.policy/` 不変更（2027-01-01）**：21 件はいずれも既存上位方針の範囲内における具体的手順・案内補完であり、ポリシー文書の改定は不要と判断した。
- **計画レビュー指摘 7 件（`planning-round1-001`〜`007`）の計画反映（2027-01-01）**：`#4` 双方向書き戻し復元と具体復元手順、`#6` 記録のみ取り込み限定・クリーン前提・`rebuild_indexes.py` 前順序、`#11` 一時コミット/退避先行の安全順序と本文リンク/`--supersedes` やり直し、`#1`〜`#21` の AC 3 / AC 4 完全対応表、既存テスト正規表現 7 点＋破棄テスト制約への対処、個別 9 項目の細部補完、`001-gap-analysis.md` 全行番号とオプション説明の実物一致修正を反映した。
