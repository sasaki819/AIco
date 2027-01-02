---
id: planning-round1-005-existing-test-regex-collisions-missed-in-plan
title: test_user_guide.py の既存正規表現制約との衝突見落とし
status: done
created: 2027-01-01 22:09:38
updated: 2027-01-01 22:22:39
severity: major
reviewer: worker-high
---

# test_user_guide.py の既存正規表現制約との衝突見落とし

## 対象

- **対象ファイル**：[plan.md](../../plan.md) §2（`#12`・`#13`・`#16`・`#18`・`#19`・`#20`）・§3、[001-gap-analysis.md](../../notes/001-gap-analysis.md) §3
- **比較基点**：`1eac0d5 (+uncommitted)`

## 指摘内容と根拠

`tests/test_user_guide.py` および `tests/test_daily_scripts.py` の既存テスト制約に対し、以下の衝突見落としがある。

| 対象項目 | 衝突する既存テストと行番号 | 見落とされている制約 |
| :--- | :--- | :--- |
| `#13`（`aico-ticket-cancel` 報告形式） | `tests/test_user_guide.py:1636`（`test_search_commands_in_skills_match_spec`） | `docs/03.spec/06.skills.md` の `#### \`aico-ticket-cancel\`` 節から `` `(git (?:grep|branch|diff) [^`]+)` `` を抽出して完全一致比較する。報告形式補足へ `git branch -d` / `-D` をそのまま同期すると失敗する |
| `#4`・`#5`（`aico-ticket-cancel`） | `tests/test_daily_scripts.py:6846`（`_written_git_commands`）<br>`tests/test_user_guide.py:1632` | `bash` コードブロック内の全 `git ` 行を固定リスト比較するため、新規の `git ` コマンドはインラインコード表記へ限定するか抽出範囲を見直す必要がある |
| `#16`（`template/AGENTS.md` L16） | `tests/test_user_guide.py:182-185`（`SHARED_RULES`）<br>`tests/test_user_guide.py:1278-1285`（`test_template_agents_md_describes_both_policies`） | 「リモートだけにあるコミットがなければ、そのまま進める」の語句間へコマンドを差し込むと正規表現に一致しなくなる（文言を崩さず前後へ括弧書き追記等が必要） |
| `#12`（`aico-ticket-status`・`aico-review`） | `tests/test_user_guide.py:41-44`（`POLICY_NEUTRAL_PHRASES`） | `git diff <統合ブランチ>...HEAD` 内の `<統合ブランチ>` 自体も `POLICY_DEPENDENT_RE` に一致するため、`POLICY_NEUTRAL_PHRASES` へのパターン追加が必須である |
| `#20`（`aico-archive.md:37`） | `tests/test_user_guide.py:53`（`POLICY_NEUTRAL_PHRASES`）<br>`tests/test_user_guide.py:447`（`SHARED_RULES`） | 「統合ブランチにある、そのブランチのチケットの `status`（`done` / `cancelled`）か、PR / MR 一覧で確かめる」が固定されており、未統合ブランチ自身の `done` 確認と混在させて書き換えると失敗する |
| `#19`（`aico-ticket-close`・`04.branching.md`） | `tests/test_user_guide.py:423-426`（`SHARED_RULES`） | 成果物競合時の既存文言が正規表現固定されており、仕様判断確認の挿入方法によっては `SHARED_RULES` の同期更新が必要となる |
| `#18`（`aico-ticket-cancel`） | `tests/test_user_guide.py:319, 363, 452`（`SHARED_RULES`）<br>`tests/test_user_guide.py:1640`（`test_step_numbers_point_to_the_intended_steps`） | `pr-only` 箇条書きのインデント（5 スペース）・先行文言および `aico-ticket-close` の手順 5 参照が正規表現で固定されている |

**推奨修正**：

- `plan.md` §3 と `001-gap-analysis.md` §3 に上記 7 行の具体的な正規表現制約を追記し、文言保持・`POLICY_NEUTRAL_PHRASES` 追加・`SHARED_RULES` 同期・抽出範囲限定の対処方針を項目ごとに確定する。
- `#13` では `docs/03.spec/06.skills.md` の `#### \`aico-ticket-cancel\`` 節に `git branch` インラインコードを書かず、`04.branching.md` への参照のみにする方針を明記する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-01）
- **理由**：`test_user_guide.py`・`test_daily_scripts.py` の既存正規表現制約 7 点の衝突対処を計画段階で明記するため。

## 修正内容

- `plan.md` §3 と `notes/001-gap-analysis.md` §3 へ、指摘の既存正規表現制約 7 点を実物ファイル照合済みの正確な行番号とともに追記し対処方針を確定した（`#13`：`tests/test_user_guide.py:1636-1638` で `06.skills.md` の `aico-ticket-cancel` 節へ `git branch` を書かず `04.branching.md` 参照のみにする、`#4`/`#5`：`tests/test_daily_scripts.py:6846-6852` と `tests/test_user_guide.py:1633-1635` に対し新規 Git コマンドはインライン表記へ限定する）。
- `#16`（`tests/test_user_guide.py:180-185, 1278-1285` の連続文字列を崩さず前後追記）、`#12`（`POLICY_NEUTRAL_PHRASES` L41-45 へ 3 点ドット `git diff` 表現追加）、`#20`（`L53, 447` の既存文言維持＋別文追記）、`#19`（`SHARED_RULES` L421-429 の同期更新）、`#18`（実物照合した `SHARED_RULES` L482, L540, L549 の 5 スペースインデント・先行文言および `test_step_numbers_point_to_the_intended_steps` L1640-1683［L1670］の手順 5 参照保持・同期）をすべて記載した。
- 関連コミット：作業ブランチ未コミット（再確認後にコミット予定）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **確認結果**：
  - [plan.md](../../plan.md) §3 および [001-gap-analysis.md](../../notes/001-gap-analysis.md) §3 に、指摘された既存正規表現制約 7 点の衝突回避・同期方針がすべて明記されたことを確認した。
  - `#13`（`06.skills.md` 該当節で `git branch` を書かず `04.branching.md` 参照のみ）、`#4`・`#5`（新規 Git コマンドはインライン表記限定）、`#16`（連続文言を崩さず前後追記）、`#12`（`POLICY_NEUTRAL_PHRASES` への 3 点ドット `git diff` 追加）、`#20`（既存固定文言維持＋別文追記）、`#19`（`SHARED_RULES` L421-429 同期）、`#18`（5 スペースインデント・先行文言・手順 5 参照の維持／同期）のいずれも実物制約に沿っている。
  - 残件の整理：`#18`・`#16` で引用しているテスト行番号の誤記（`482, 540, 549`・`1640-1683`・`180-185`）は引用行番号誤記を扱う [planning-round1-007](planning-round1-007-gap-analysis-line-numbers-and-required-opt-errors.md) で差し戻した。
  - また `#21` の `git fetch` 定型文の括弧内配置が `before_search`（`tests/test_user_guide.py:1405-1407`）と衝突する点は新規指摘 [planning-round2-001](planning-round2-001-status-git-fetch-regex-position.md) として登録した。
- **実行環境**：Linux / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）は未確認、模擬リポジトリおよび自動テスト実行（planning 成果物の静的事前照合のため対象外）
