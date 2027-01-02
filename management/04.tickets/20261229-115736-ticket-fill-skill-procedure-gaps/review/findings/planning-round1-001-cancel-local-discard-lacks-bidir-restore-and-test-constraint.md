---
id: planning-round1-001-cancel-local-discard-lacks-bidir-restore-and-test-constraint
title: local-update 起票破棄（#4）の双方向書き戻し復元・具体操作・テスト制約漏れ
status: done
created: 2027-01-01 22:09:38
updated: 2027-01-01 22:22:38
severity: major
reviewer: worker-high
---

# local-update 起票破棄（#4）の双方向書き戻し復元・具体操作・テスト制約漏れ

## 対象

- **対象ファイル**：[plan.md](../../plan.md) §1（`#4`）・§2（`aico-ticket-cancel` `#4`）・§3、[001-gap-analysis.md](../../notes/001-gap-analysis.md) §1（`#4`）・§3
- **比較基点**：`1eac0d5 (+uncommitted)`

## 指摘内容と根拠

`#4`（`local-update` の未着手・未コミット起票破棄）の計画に、以下の 3 点が抜けている。

- **双方向書き戻しの復元漏れ**：`local-update` で `create_ticket.py` に `--parent`・`--discussion`・`--adr` を指定すると、相手側既存記録の frontmatter（および議事録・ADR の `updated`）へ双方向書き戻しが発生する。  
  `plan.md` §1 は「チケットフォルダ削除・`followups` 復元・一覧を戻す」しか挙げておらず、これら相手側記録の差分を戻さないと、存在しないチケット ID が残り `doctor.py` Category 6 が `ERROR` となる。
- **具体操作の未定義**：未追跡のチケットフォルダ削除、追跡済みファイル（`followups`・双方向参照・一覧ファイル）の復元手順が具体化されていない。  
  仮に一覧ファイルへ `git restore` を案内すると、他作業の未コミット変更が混在していた場合に消失するリスクがある。  
  逆に `rebuild_indexes.py` を使う場合は、`test_local_update_prerequisites_and_rebuild_commands_are_kept` の制約（トップレベル番号付き手順限定・実行例 1 回固定）と衝突するため、配置先の決定が必要である。
- **既存テスト制約の見落とし**：`tests/test_user_guide.py:1756-1799` の `test_pr_only_start_split_and_discard_rules_are_stated` が、`aico-ticket-cancel` の `### 1. 中止確定` 順序および `## 完了条件と状態更新`（L74）の `` `pr-only` で記録を残さず破棄した場合は `` を検証しているが、`plan.md` にも `001-gap-analysis.md` にも言及がない。

| 根拠箇所 | 確認した事実 |
| :--- | :--- |
| `template/management/scripts/create_ticket.py:101-149` | `--parent`・`--discussion`・`--adr` 指定時に `sync_bidirectional_ref()` を呼び、`--followup-from` 時は `followups` を追記する |
| `docs/03.spec/02.records-and-templates.md` §2.3 | `local-update` の双方向書き戻しで議事録・ADR は `updated` も更新する |
| `tests/test_user_guide.py:1342-1376` | `rebuild_indexes.py` 実行例は 1 回固定、言及行はトップレベル番号付き手順（`\d+\. `）限定 |
| `tests/test_user_guide.py:1756-1799` | `test_pr_only_start_split_and_discard_rules_are_stated` が破棄記述と完了条件を固定 |

**推奨修正**：

- `#4` の復元対象へ、`--parent`・`--discussion`・`--adr` で書き戻された相手側記録の復元を加える。
- 未追跡のチケットフォルダ削除、追跡変更の差分確認と復元（`git restore` は他未コミット変更がない前提とし、`rebuild_indexes.py` を使う場合はトップレベル手順制約との整合を明示）を具体化する。
- `test_pr_only_start_split_and_discard_rules_are_stated` をテスト制約・同期更新対象へ追加する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-01）
- **理由**：`#4` の `local-update` 未コミット起票破棄で双方向書き戻し復元・具体復元操作・既存破棄テスト制約を計画段階で確定するため。

## 修正内容

- `plan.md` §1（`#4`）・§2（`aico-ticket-cancel` `#4`）・§3 および `notes/001-gap-analysis.md` §1（`#4`）・§3 へ、復元対象（未追跡チケットフォルダ、`--followup-from` の `followups`、`--parent`・`--discussion`・`--adr` で双方向書き戻しされた相手側既存記録の frontmatter および議事録・ADR の `updated`、一覧ファイル）を追記した。
- 具体復元手順（①未追跡フォルダ削除、②`git diff` による他作業の未コミット変更混在確認、③混在なし時は追跡済み相手側記録・`followups`・一覧を復元し、混在時は手動で該当追記のみ戻して `rebuild_indexes.py` を使う場合はトップレベル番号付き手順制約に従い再生成する）を具体化した。
- `tests/test_user_guide.py:1756-1797` の `test_pr_only_start_split_and_discard_rules_are_stated`（`aico-ticket-cancel` `### 1. 中止確定` 順序および `## 完了条件と状態更新` 破棄文言固定）をテスト制約・同期更新対象へ追加した。
- 関連コミット：作業ブランチ未コミット（再確認後にコミット予定）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **確認結果**：
  - [plan.md](../../plan.md) §1（`#4`）・§2（`aico-ticket-cancel` `#4`）・§3 および [001-gap-analysis.md](../../notes/001-gap-analysis.md) §1・§3 に、復元対象（未追跡チケットフォルダ、`--followup-from` の `followups`、`--parent`・`--discussion`・`--adr` による相手側既存記録の frontmatter および議事録・ADR の `updated`、一覧ファイル）が明記されたことを実物照合した（`create_ticket.py:101-149`・`02.records-and-templates.md:116-117` と一致）。
  - 具体復元手順（未追跡フォルダ削除、`git diff` で他作業の未コミット変更確認、混在なし時は追跡済みファイルを復元、混在時は該当追記のみ手動で戻し `rebuild_indexes.py` を使う場合はトップレベル番号付き手順制約に従う）が明記されている。
  - `tests/test_user_guide.py:1756-1797`（`test_pr_only_start_split_and_discard_rules_are_stated`）の制約と `pr-only` 破棄手順・完了条件の保持方針が追加されている。
  - 補足（実装時の留意）：`--followup-from` 実行時は Runbook 実施記録の `updated` も更新されるため（`create_ticket.py:146`）、復元時は `git restore` 等で起票前の内容へ戻す表現が望ましい。
- **実行環境**：Linux / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）は未確認、模擬リポジトリおよび自動テスト実行（planning 成果物の静的事前照合のため対象外）
