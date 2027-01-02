---
id: 001-gap-analysis
title: 21件の手順補完・文書同期・テスト制約の調査メモ
created: 2027-01-01 21:49:56
updated: 2027-01-01 22:36:35
---

# 21件の手順補完・文書同期・テスト制約の調査メモ

## 概要

スキル `aico-write-markdown` を適用して記述を整えた調査メモである。  
チケット [20261229-115736-ticket-fill-skill-procedure-gaps](../index.md) の計画策定にあたり、全 21 件の発見時記録・配布原本スキル・`template/AGENTS.md`・`docs/03.spec/`・`docs/04.user-guide/`・既存テスト制約を実物照合した。

## 内容

### 1. 21 件の実物照合と同期更新マップ

- 21 件すべてが現行の配布原本（コアスキル 7 本・任意スキル `template/management/templates/optional-skills/aico-archive.md`・`template/AGENTS.md`）に未反映であることを確認した。
- `docs/02.policy/` は上位方針（`04.process-definition.md`・`05.branching.md` 等）と整合済みであり、変更不要と判断した。
- `docs/04.user-guide/` の更新分はすべて `template/management/01.manual/` へ同一バイト列で同期する。

| # | 配布原本の対象（実物行番号） | 仕様書（`docs/03.spec/`）同期箇所 | ユーザーガイド（`docs/04.user-guide/`）同期箇所 | 補う要点 |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `aico-ticket-close/SKILL.md`（L54-55, L67-71, L112） | `04.branching.md:81-83`<br>`06.skills.md:417-421` | `02.tutorial.md:122`<br>`04.user-guide.md:86` | `local-update` で PR / MR 統合後は統合ブランチを `git pull --ff-only` で最新化してから一覧再生成し、push を案内する |
| 2 | `aico-ticket-close/SKILL.md`（L73-86） | `04.branching.md:195-197` | `04.user-guide.md:180` | 途中で区切って閉じるとき、既存の起票済みチケットへ引き継ぐ場合は新規起票を省略し本チケット側へリンクのみ記録する（作業ブランチ上で引き継ぎ先を編集しない） |
| 3 | `aico-ticket-close/SKILL.md`（L21, L88-99） | `04.branching.md:81, 157-167`<br>`06.skills.md:156, 402, 416` | `04.user-guide.md:195-293`（8 節 FAQ へ追加） | 完了後に PR / MR で修正を求められた場合の手順を `pr-only` 限定から外し、`local-update` での PR / MR 統合前修正にも適用する（`04.branching.md` は共通節 `3.4` へ切り出す） |
| 4 | `aico-ticket-cancel/SKILL.md`（L33-38, L74） | `04.branching.md:82`<br>`06.skills.md:456` | 更新不要 | 未決確定（案 A）：`local-update` で未着手かつ統合ブランチへ未コミットの起票のみ破棄可とし、フォルダ削除・`git diff` 確認後の相手側書き戻し（`--parent` / `--discussion` / `--adr` および `updated`）・`followups`・一覧を復元し、コミット済みは `cancelled` を残す |
| 5 | `aico-ticket-cancel/SKILL.md`（L55-58） | `04.branching.md:179`<br>`06.skills.md:456-457` | `06.pr-only-workflow.md:359` | 未達成 AC・`plan.md` 未完了ステップは `[ ]` のまま残し、`pr-only` は `git merge-base` からの分岐点復元（リネーム時は旧パス復元＋新パス `git rm`）、`local-update` は中止記録コミット後に記録のみ取り込みコミットする |
| 6 | `aico-ticket-cancel/SKILL.md`（L61-70） | `06.skills.md:458-464`<br>`07.scripts.md:235, 314-317` | 更新不要 | 成果物を残さず記録のみ取り込みコミットした後に限定し、クリーンな統合ブランチ（または `--committed-only`）で手順 2 前に `update_changed_files.py --ticket <ID> --json` を実行する（一部残す場合は作業ブランチ側で統合前に更新する） |
| 7 | `aico-discuss/SKILL.md`（L18） | `04.branching.md:143-146`<br>`06.skills.md:266, 270` | `06.pr-only-workflow.md:44-73, 299-311`（任意補足） | `pr-only` で現在の管理用ブランチが統合済みでないことを PR / MR 一覧や最新化した統合ブランチの記録で確認し、統合済みなら使い回さず作り直す |
| 8 | `aico-discuss/SKILL.md`（L34-35） | `06.skills.md:272` | `06.pr-only-workflow.md:323-324` | `pr-only` で統合済みチケット・ADR について後から議事録を作る場合、既存記録は変えず議事録側へ `--add tickets=<ID>` / `--add adrs=<ID>` と本文リンクを書く具体例を補う |
| 9 | `aico-ticket-status/SKILL.md`（L37, L46） | `06.skills.md:196-198` | `06.pr-only-workflow.md:255-268, 369-374` | 完了後に統合前 PR / MR で修正を求められた場合、`aico-ticket-close` の修正対応手順へ進む案内を追記する |
| 10 | `aico-ticket-implement/SKILL.md`（L23-29） | `06.skills.md:387-390` | 更新不要 | 未決確定（案 A）：途中コミットは必須とせず、「区切りのよい検証後にコミットする場合は検証を終えてから」「別作業へ移る場合は `AGENTS.md` に従う（検証途中でも可）」と分けて目安を明記する |
| 11 | `aico-create-adr/SKILL.md`（L37-47） | `04.branching.md:148-155`<br>`06.skills.md:282` | `06.pr-only-workflow.md:326-346` | `pr-only` の作成済み ADR 先行統合手順（`plan.md` 追記＋一時コミット→管理用ブランチへ `git checkout` 配置・未マージ本文リンク除去・`--supersedes` 再実行→作業ブランチ側 `git rm`・参照除去→取り込み・`adrs` 記録）を安全順序へ改訂する |
| 12 | `aico-ticket-status/SKILL.md`（L26）<br>`aico-review/SKILL.md`（L15） | `03.workflow.md:157`<br>`06.skills.md:475, 489` | 更新不要 | 「統合ブランチとの差分」を分岐後の変更比較（`git diff <統合ブランチ>...HEAD`、未コミット差分も含めて確認）で明記する |
| 13 | `aico-ticket-close/SKILL.md`（L112）<br>`aico-ticket-cancel/SKILL.md`（L79-81） | `04.branching.md:84` | `04.user-guide.md:86-87`<br>`06.pr-only-workflow.md:234` | 未決確定（案 A）：導入先運用委任を維持しつつ、統合完了確認後の任意削除例（merge は `git branch -d`、squash / rebase は確認後 `git branch -D`）をガイドと完了・中止報告補足で案内する |
| 14 | `optional-skills/aico-archive.md`（L48-49, L59-60） | `06.skills.md:224-225` | `06.pr-only-workflow.md:299-301`（整合確認） | アーカイブ・一覧更新・`doctor.py` 確認後に変更をコミットする手順（`local-update` は統合ブランチでコミット・必要に応じ push、`pr-only` は管理用ブランチでコミットし取り込み確認後に PR / MR 統合）を明記する |
| 15 | `aico-discuss/SKILL.md`（L33-35） | `06.skills.md:272` | 更新不要 | `local-update` で既存チケット・ADR へ関連付ける `update_frontmatter.py --file <議事録のパス> --add tickets=<チケットID> --json` と、スクリプトによる相手側自動書き戻し（チケット `updated` 不変・ADR 更新・本文リンク手動追記・競合時 `aico-ticket-close` 参照）を明記する |
| 16 | `template/AGENTS.md`（L16 行内） | `04.branching.md:65` | `04.user-guide.md:72-73` | `local-update` の未 push コミット時にリモートのみコミット有無を確かめる `git log <統合ブランチ>..origin/<統合ブランチ>` を L16 行内へ追記する（37 行維持） |
| 17 | `optional-skills/aico-archive.md`（L51-55） | `06.skills.md:226-229` | 更新不要 | 未決確定（案 A）：種別ごとの移動先・管理対象 `.md` の `../` 補正・元フォルダ残存確認タイミング（未統合ブランチ確認時やマージ直後）を手動直し方に追記し、`doctor.py` 自動検出は別チケット `20261229-115736-ticket-warn-stale-base-and-started-tickets` へ引き継ぐ |
| 18 | `aico-ticket-cancel/SKILL.md`（L59） | `04.branching.md:86-100, 181`<br>`06.skills.md:457` | 更新不要 | `pr-only` 中止時の取り込み前コミット時点と、記録本文（`## 親子チケット・関連` 等）が競合した場合に統合ブランチ側の `archived/` 更新と作業ブランチ側の中止記述の両方を残す解消方針を明記する |
| 19 | `aico-ticket-close/SKILL.md`（L56-58） | `04.branching.md:113-116`<br>`06.skills.md:415` | `06.pr-only-workflow.md:230-231`（任意補足） | `pr-only` の成果物競合時は解消前に仕様判断を人間へ確認し、既存仕様内なら `done` のまま取り込みコミット・検証・更新（仕様・AC 変更時は `--force` で `closing / working` へ戻し「4. 完了後に PR / MR で修正を求められた場合」同様に接続）とし、リンク切れ説明を整える |
| 20 | `optional-skills/aico-archive.md`（L37, L53-55）<br>`aico-ticket-close/SKILL.md`（L56, L71）<br>`aico-ticket-cancel/SKILL.md`（L63-64） | `06.skills.md:221, 226-229, 420` | 更新不要 | 既存の「統合ブランチ上で統合済みか確認」と未統合ブランチのチケット自体が完了済みか確認する `git show <ブランチ>:<管理ルート>/04.tickets/<チケットID>/index.md` の 2 用途を分け、手動リンク修正時は `updated` を変更しない旨を明記する |
| 21 | `aico-ticket-status/SKILL.md`（L28-46） | `06.skills.md:190-198` | 更新不要（必要時 `04.user-guide.md:87` 補足） | `local-update` で統合ブランチ上から照会時に古い記録から `open`（`aico-ticket-start`）と出た場合、リモートがある場合の `git fetch` 後に `git show <作業ブランチ>:<管理ルート>/04.tickets/<チケットID>/index.md` 等で実態確認し、`done` / `cancelled` は統合・一覧再生成、`in-progress` は作業ブランチ再開へ読み替える |

### 2. `#16` の Git 実測結果（2027-01-01）

- 一時 bare リポジトリと 2 clone で、作業ブランチ上から `git fetch origin main:main` が non-fast-forward（終了コード `1`）で失敗した直後の `git log --oneline main..origin/main` を実測した。
- 追加の `git fetch` を実行する前から `origin/main` は最新化されており、リモートのみコミットが正確に検出されることを確認した（別 worktree 拒否やネットワーク障害時は除く）。

### 3. `tests/test_user_guide.py`・`tests/test_daily_scripts.py` の主要制約と対処方針

| 制約テスト（実物行番号） | 実物制約（地雷箇所） | 対処方針 |
| :--- | :--- | :--- |
| `test_template_agents_md_describes_both_policies`（`test_user_guide.py:1222-1295`）<br>`SHARED_RULES`（`test_user_guide.py:181-185`） | `template/AGENTS.md` の 40 行上限（現在 37 行）・固定行オフセット（`head+1..+6`）・「リモートだけにあるコミットがなければ、そのまま進める」の連続文字列検証（L182, L1280） | `#16` は連続文字列を崩さず前後へ括弧書き（または先行文）で L16（`head+5`）1 行内へ追記し、全 37 行を維持する |
| `test_skills_state_policy_for_integration_branch_and_index_operations`（`test_user_guide.py:1297-1309`）<br>`POLICY_NEUTRAL_PHRASES`（`test_user_guide.py:41-75`） | `統合ブランチ\|一覧\|rebuild_indexes.py\|ローカルマージ` 等を含む行は `local-update` / `pr-only` 明示または `POLICY_NEUTRAL_PHRASES` 一致が必須（L42-44, L53） | 全追記行でポリシー区分を明示し、`#12` は 3 点ドット `git diff` 表現を `POLICY_NEUTRAL_PHRASES`（L41-45）へ追加し、`#20` は L53 の既存文言を保持したまま別文追記する |
| `test_local_update_prerequisites_and_rebuild_commands_are_kept`（`test_user_guide.py:1342-1376`） | `REBUILD_COMMAND_SKILLS` 5 スキルでは `rebuild_indexes.py` 実行例は 1 回固定、かつ言及行はトップレベル番号付き手順（`\d+\. `）限定 | `#1`・`#4`・`#6` で `rebuild_indexes.py` への言及を子項目へ書かずトップレベル手順へ収め、実行例 1 回固定を維持する |
| `test_integration_branch_is_updated_only_by_commands_that_stop_on_divergence`（`test_user_guide.py:1400-1425`） | 全配布文書で `git pull` / `git fetch` / `git reset --hard` を厳格制限（前置き `git fetch` は行頭 `- ` または句点 `。` 直後の「リモートがある場合は、先に \`git fetch\` する」定型文のみ許容［L1405-1407］） | `#1` は `git pull --ff-only`、`#5` は `git checkout <分岐点> -- <パス>` と `git rm` を用いて `git reset --hard` を書かず、`#21` の `git fetch` は行頭 `- ` または句点 `。` 直後の独立文として配置する |
| `test_search_commands_in_skills_match_spec`（`test_user_guide.py:1612-1638`）<br>`_written_git_commands`（`test_daily_scripts.py:6846-6852`） | `aico-ticket-cancel`・`aico-ticket-close`・`aico-archive` の全 `bash` ブロック内 `git ` 行、および `06.skills.md` 該当節（L1636 で `aico-ticket-close` のみ除外、L1637 で抽出）のインライン `` `git (?:grep\|branch\|diff) ...` `` を固定照合 | `#4`・`#5` の新規 Git コマンドはインラインコード表記へ限定し、`#13` では `06.skills.md` の `#### \`aico-ticket-cancel\`` 節へ `git branch` を書かず `04.branching.md` 参照のみとする |
| `test_step_numbers_point_to_the_intended_steps`（`test_user_guide.py:1640-1689`）<br>`SHARED_RULES`（`test_user_guide.py:484, 537, 542, 547`） | `aico-ticket-cancel` の `pr-only` 箇条書き 5 スペースインデント（` {5}- `、L484, L537）・先行文言（L542, L547）および `aico-ticket-close` 手順 5 参照（L1670）を正規表現と `count` で厳密固定 | `#18` は 5 スペースインデント・先行文言・手順 5 参照を維持または同期更新し、手順番号変更時はテスト側 `count` と期待本文を同期する |
| `test_rules_repeated_in_several_documents_agree`（`test_user_guide.py:1378-1398`）<br>`SHARED_RULES`（`test_user_guide.py:140-141, 421-429, 447, 519-530`）<br>`test_ticket_close_states_unmet_ac_partial_close_and_rework_steps`（`test_user_guide.py:1708-1754`） | 見出し完全一致＋正規表現＋直後否定形禁止（`#3` 見出しは L140-141, L519-522, L527-528, L1740, L1753、`#19` 競合文言は L423, L426、`#20` 統合済み確認は L447） | `#3` の見出し変更・節切出し（`04.branching.md` `### 3.4`）と `#19` の分岐挿入を `SHARED_RULES` および `test_ticket_close_states_unmet_ac_partial_close_and_rework_steps` へ同期し、新規共通決まりも `SHARED_RULES` へ追加する |
| `test_pr_only_start_split_and_discard_rules_are_stated`（`test_user_guide.py:1756-1797`） | `aico-ticket-cancel` `### 1. 中止確定` 内の `pr-only` 破棄手順順序（L1779-1787）および `## 完了条件と状態更新` 破棄文言（L1788-1790）を固定検証 | `#4`（`local-update` 起票破棄）は既存の `pr-only` 破棄手順順序および完了条件の連続文言を崩さない位置に別段落・別項目として追記する |
| `test_skill_command_examples_include_required_options`（`test_user_guide.py:906-928`） | スキル内コードフェンスの `/scripts/<name>.py` 行は `argparse` で `required=True` の引数（例：`update_frontmatter.py` の `--file`、L68）を同一行へ含める必要あり（`update_changed_files.py` の `--ticket` は `default=None` の任意オプション［L46］だが統合ブランチ上では自動特定できないため指定が必要） | `#6`（`update_changed_files.py --ticket <チケットID> --json`）・`#15`（`update_frontmatter.py --file <議事録のパス> ...`）等の実行例は必須・運用上必要な引数を同一行に収める |
| `test_user_guide_and_template_manual_exact_sync`（`test_user_guide.py:699-713`）<br>`test_markdown_bullets_unified_to_hyphen_in_scope`（`test_user_guide.py:1046-1107`） | ガイド 7 ファイルのバイト完全一致、`FORBIDDEN_TERMS` 不使用、ソフト改行禁止、箇条書き `- ` 統一 | ガイド更新後に `template/management/01.manual/` へ同期し、`tests/test_user_guide.py` 全件で検証する |

### 4. AC 3 / AC 4 の 21 件完全対応表

- **AC 3 実装先**：`tests/test_daily_scripts.py` の `TestPolicyProcedures`（L6240 以降）へ模擬 Git リポジトリ・bare リモート・複数 clone 上で再現テストを追加する。
- **AC 4 実装先**：`tests/test_user_guide.py` の既存テスト同期・`SHARED_RULES` 登録・新規 `test_procedure_gap_guidance_is_stated` で抜け検出を行う。

| # | AC 3（模擬リポジトリ検証シナリオ・分岐／対象外理由） | AC 4（担当テスト関数・検証対象文書・`SHARED_RULES` 登録有無） |
| :-: | :--- | :--- |
| 1 | `local-update` で PR / MR 統合後に最新化せず `rebuild_indexes.py` すると一覧が更新されない挙動と、`git pull --ff-only` 後に再生成→push すると最新一覧・`doctor --strict` が通る手順を検証する | `SHARED_RULES` 新規登録・`test_local_update_prerequisites_and_rebuild_commands_are_kept`・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-close/SKILL.md`・`04.branching.md`・`06.skills.md`・`02.tutorial.md`・`04.user-guide.md` |
| 2 | `local-update` / `pr-only` で既起票チケットへ引き継ぐ場合に新規起票を省略し本チケット側リンクのみで `status: done`・`doctor --strict` が通る手順（`local-update` は統合ブランチ取り込み後に有効化・相手側不変）を検証する | `SHARED_RULES` 新規登録・`test_ticket_close_states_unmet_ac_partial_close_and_rework_steps`・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-close/SKILL.md`・`04.branching.md`・`04.user-guide.md` |
| 3 | `local-update` で完了確定後に PR / MR 統合前修正を求められ、`--force` で `closing / working` へ戻して再確認・再確定し、統合後に一覧再生成・`doctor --strict` が通る手順を検証する | `SHARED_RULES` 同期更新・`test_ticket_close_states_unmet_ac_partial_close_and_rework_steps` 同期・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-close/SKILL.md`・`04.branching.md`・`06.skills.md`・`04.user-guide.md` |
| 4 | ① `local-update` で `--parent`・`--discussion`・`--adr`・`--followup-from` 付きの未コミット起票をフォルダ削除＋`git diff` 確認後に相手側（`updated` 含む）・`followups`・一覧復元（他未コミット変更混在時は該当追記のみ手戻し＋`rebuild_indexes.py`）して `doctor --strict` 通過、② コミット済み起票は `cancelled` を残す分岐を検証する | `SHARED_RULES` 新規登録・`test_pr_only_start_split_and_discard_rules_are_stated` 保持・`test_local_update_prerequisites_and_rebuild_commands_are_kept`・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-cancel/SKILL.md`・`04.branching.md`・`06.skills.md` |
| 5 | ① `pr-only` で未達成 AC・`plan.md` `[ ]` 維持のまま `git merge-base` からの分岐点復元（新規 `git rm`・リネーム時は旧パス復元＋新 `git rm`）、② `local-update` で中止記録コミット後に `git checkout <作業ブランチ> -- <チケットフォルダ>` で記録のみ取り込みコミットを検証する | `SHARED_RULES` 新規登録・`test_integration_branch_is_updated_only_by_commands_that_stop_on_divergence`・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-cancel/SKILL.md`・`04.branching.md`・`06.skills.md`・`06.pr-only-workflow.md` |
| 6 | ① 成果物を残さず記録のみ取り込みコミット後にクリーンな統合ブランチで `rebuild_indexes.py` 前に `update_changed_files.py --ticket <ID> --json` 実行→`## 変更ファイル` 消去→`doctor --strict` 通過、② 一部成果物を残す場合は作業ブランチ側で統合前に更新する対比、③ `--committed-only` の未コミット混入抑止を検証する | `SHARED_RULES` 新規登録・`test_skill_command_examples_include_required_options`・`test_local_update_prerequisites_and_rebuild_commands_are_kept`・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-cancel/SKILL.md`・`06.skills.md`・`07.scripts.md` |
| 7 | `pr-only` で統合済み管理用ブランチを使い回さず、最新化した統合ブランチの記録・PR / MR 状況で未統合確認（統合済みなら新規管理用ブランチ作成）し `doctor --strict` 通過を検証する | `SHARED_RULES` 新規登録・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-discuss/SKILL.md`・`04.branching.md`・`06.skills.md`・`06.pr-only-workflow.md` |
| 8 | `pr-only` で統合済みチケット・ADR を変えず、管理用ブランチで作成した議事録側へ `update_frontmatter.py --add tickets=<ID>` / `adrs=<ID>` と本文相対リンクを記録して `doctor --strict` 通過を検証する | `SHARED_RULES` 新規登録・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-discuss/SKILL.md`・`06.skills.md`・`06.pr-only-workflow.md` |
| 9 | **対象外**（理由：既存コマンドへの状態案内文の追加であり、新規の状態遷移コマンドやファイル操作手順は `#3` 側で検証するため。`ticket_status.py` の統合外 `aico-ticket-close` 返却は `#3` テスト内で確認する） | `SHARED_RULES` 新規登録・`test_review_steps_and_status_rereading_conditions_match` 整合・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-status/SKILL.md`・`06.skills.md`・`06.pr-only-workflow.md` |
| 10 | **対象外**（理由：任意運用の途中コミット時期目安であり、スクリプト状態遷移やブランチ操作手順の新規分岐を伴わないため） | `SHARED_RULES` 新規登録・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-implement/SKILL.md`・`06.skills.md`（`AGENTS.md:14` との非矛盾表現を検証） |
| 11 | 作業ブランチで `accepted --supersedes` 済み・`index.md` / `plan.md` / `notes/` 参照ありの ADR に対し、① `plan.md` 追記＋一時コミット→② 管理用ブランチへ `git checkout` 配置→③ 本文未マージ参照除去・旧 ADR `--supersedes` 再実行・PR 統合→④ 作業ブランチ側 `git rm`・旧 ADR 戻し・参照除去→⑤ 取り込み・`adrs` 記録・`[x]` 化・`doctor --strict` 通過を検証する | `SHARED_RULES` 既存ルール拡張＋新規登録・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-create-adr/SKILL.md`・`04.branching.md`・`06.skills.md`・`06.pr-only-workflow.md` |
| 12 | 統合ブランチ側へ別チケットの変更が進んだ状態で作業ブランチから `git diff <統合ブランチ>...HEAD` を実行し、別作業の変更が混入せず分岐後の変更のみ抽出されることを検証する | `POLICY_NEUTRAL_PHRASES` 追加・`SHARED_RULES` 新規登録・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-status/SKILL.md`・`aico-review/SKILL.md`・`03.workflow.md`・`06.skills.md` |
| 13 | merge・squash・rebase 各統合方式の模擬リポジトリで統合完了後に `git branch -d`（merge で成功）・`git branch -D`（squash / rebase は `-d` が拒否されるため統合確認後に `-D` で削除成功）を検証する | `SHARED_RULES` 新規登録・`test_search_commands_in_skills_match_spec` 衝突回避・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-close/SKILL.md`・`aico-ticket-cancel/SKILL.md`・`04.branching.md`・`04.user-guide.md`・`06.pr-only-workflow.md` |
| 14 | `local-update`（統合ブランチでアーカイブ後にコミット・push 確認）と `pr-only`（管理用ブランチでアーカイブ後にコミット→最新統合ブランチ取り込み→`doctor --strict`→PR 統合）の双方を検証する | `SHARED_RULES` 新規登録・`test_procedure_gap_guidance_is_stated`<br>対象：`optional-skills/aico-archive.md`・`06.skills.md`・`06.pr-only-workflow.md` |
| 15 | `local-update` で `update_frontmatter.py --file <議事録のパス> --add tickets=<ID> --json`（および `adrs=<ID>`）による相手側自動書き戻し（チケット `updated` 不変・ADR 更新）と作業中チケット競合時の解消を検証する | `SHARED_RULES` 新規登録・`test_skill_command_examples_include_required_options`・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-discuss/SKILL.md`・`06.skills.md` |
| 16 | `local-update` で未 push コミットがある統合ブランチに対し `git log <統合ブランチ>..origin/<統合ブランチ>` がリモートのみコミットの有無（2 パターン）を正確に判定できることを検証する | `test_template_agents_md_describes_both_policies` 同期・`SHARED_RULES` 既存/新規登録・`test_procedure_gap_guidance_is_stated`<br>対象：`template/AGENTS.md`・`04.branching.md`・`04.user-guide.md` |
| 17 | 別ブランチがアーカイブ対象チケットに `artifacts/`・管理対象 `notes/` を追加して統合後に元フォルダが残存する状態から、中身を `archived/<対象>/`（実施記録は `<runbook>/records/archived/<実施記録>/`）へ移設・`notes/` 移動時 `../` 補正・元フォルダ削除後に `doctor --strict` 通過を検証する | `SHARED_RULES` 新規登録・`test_procedure_gap_guidance_is_stated`<br>対象：`optional-skills/aico-archive.md`・`06.skills.md` |
| 18 | `pr-only` で中止記録をコミット後に最新統合ブランチを取り込み、記録本文（`## 親子チケット・関連` 等）で統合ブランチ側 `archived/` 反映と作業ブランチ側中止追記が競合した際に双方を残して解消し `doctor --strict` 通過を検証する | `SHARED_RULES`（L484, L537, L542, L547）同期/新規登録・`test_step_numbers_point_to_the_intended_steps` 維持・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-cancel/SKILL.md`・`04.branching.md`・`06.skills.md` |
| 19 | `pr-only` 取り込みの成果物競合で 2 分岐（① 既存仕様内：`done` のまま検証・変更ファイル・DoD 更新・再コミット、② 仕様・AC 変更：`--force` で `closing / working` へ戻し `plan.md`・AC 更新・取り込みコミット・再確認・再確定）を再現し `doctor --strict` 通過を検証する | `SHARED_RULES`（L421-429）同期＋新規登録・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-close/SKILL.md`・`04.branching.md`・`06.skills.md`・`06.pr-only-workflow.md` |
| 20 | 未統合ブランチ上のチケット自体の完了状態を `git show <ブランチ>:<管理ルート>/04.tickets/<チケットID>/index.md` で確認する分岐と、リンク切れ手動修正時に `updated` を変えず `doctor --strict` が通ることを検証する | `POLICY_NEUTRAL_PHRASES:53`・`SHARED_RULES:447` 維持＋新規登録・`test_procedure_gap_guidance_is_stated`<br>対象：`optional-skills/aico-archive.md`・`aico-ticket-close/SKILL.md`・`aico-ticket-cancel/SKILL.md`・`06.skills.md` |
| 21 | `local-update` で作業ブランチ上が `done`（または `cancelled`・`in-progress`）のチケットを統合ブランチから照会し `ticket_status.py` が `open` を返した際に、`git fetch` 後の `git show <作業ブランチ>:<管理ルート>/04.tickets/<チケットID>/index.md` 等で実態確認して統合・一覧再生成（または再開）へ読み替える手順を検証する | `SHARED_RULES` 新規登録・`test_integration_branch_is_updated_only_by_commands_that_stop_on_divergence` 定型文準拠・`test_procedure_gap_guidance_is_stated`<br>対象：`aico-ticket-status/SKILL.md`・`06.skills.md`・`04.user-guide.md` |

## 結論・残件

- 未決事項 4 点（#4・#10・#13・#17）はすべて推奨案（案 A）で人間合意済みであり、全 21 件の対応方針を `plan.md` へ確定した。
- #17 の `doctor.py` 自動検出はスクリプト無変更の DoR に従い、統合ブランチ側で別途 `20261229-115736-ticket-warn-stale-base-and-started-tickets` へ引き継ぐ。
- 計画レビュー指摘 7 件（`planning-round1-001`〜`007`）の実物照合結果を本メモおよび `plan.md` へ反映済みである。
