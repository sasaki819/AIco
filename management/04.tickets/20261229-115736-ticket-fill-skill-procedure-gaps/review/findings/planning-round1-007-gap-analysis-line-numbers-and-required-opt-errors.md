---
id: planning-round1-007-gap-analysis-line-numbers-and-required-opt-errors
title: notes/001-gap-analysis.md の引用行番号と必須オプション説明の誤記
status: done
created: 2027-01-01 22:09:38
updated: 2027-01-01 22:37:45
severity: minor
reviewer: worker-high
---

# notes/001-gap-analysis.md の引用行番号と必須オプション説明の誤記

## 対象

- **対象ファイル**：[001-gap-analysis.md](../../notes/001-gap-analysis.md) §1・§3
- **比較基点**：`1eac0d5 (+uncommitted)`

## 指摘内容と根拠

`notes/001-gap-analysis.md` の引用行番号および必須オプション説明に、実物と異なる記載が複数ある（なお `template/AGENTS.md` の `L16` = `head+5` および全 37 行は実物と一致している）。

### 1. 引用行番号の誤記

| ファイル | 誤記（記載値） | 実物内容 | 正しい行番号 |
| :--- | :--- | :--- | :--- |
| `docs/03.spec/06.skills.md` | `L155`（`#3`） | `aico-ticket-implement` 行 | `L156`（`aico-ticket-close` 行） |
| `docs/03.spec/06.skills.md` | `L219`（`#20`） | 1 つ目の `git diff` コマンド | `L221`（統合済み確認） |
| `docs/03.spec/06.skills.md` | `L225-228`（`#17`） | `L225` は `pr-only` 再取り込み | `L226-229`（先にアーカイブした場合の直し方） |
| `docs/03.spec/06.skills.md` | `L401`（`#3`） | 途中で区切って閉じる場合 | `L402`（完了後修正） |
| `docs/03.spec/06.skills.md` | `L419`（`#20`） | 一覧・ダッシュボード再生成 | `L420`（リンク切れ確認・修正） |
| `docs/03.spec/06.skills.md` | `L474`（`#12` `aico-ticket-status`） | `ticket_status.py` 実行 | `L475`（統合ブランチとの `git diff`） |
| `docs/03.spec/06.skills.md` | `L490`（`#12` `aico-review`） | `- **前提条件**：` | `L489`（`統合ブランチとの差分`） |
| `docs/03.spec/04.branching.md` | `L64`（`#16`） | 空行 | `L65-67` |
| `docs/03.spec/04.branching.md` | `L178`（`#5`） | 空行 | `L179` |
| `docs/03.spec/04.branching.md` | `L180`（`#18`） | `## 変更ファイル` 更新 | `L181`（取り込み・競合） |
| `docs/03.spec/04.branching.md` | `L194-196`（`#2`） | `L194` は合意ステップ 1 | `L195-197`（後続チケット起票） |
| `aico-ticket-close/SKILL.md` | `L22`（`#3`） | 統合ブランチ側の前提条件 | `L21`（完了後修正） |
| `aico-ticket-close/SKILL.md` | `L61-66`（`#1`） | 手順 1（競合解消） | `L67-71`（一覧再生成・リンク確認） |
| `aico-ticket-close/SKILL.md` | `L68-80`（`#2`） | `L68-71` は統合ブランチ側 | `L73-86`（3. 途中で区切って閉じる場合） |
| `aico-ticket-close/SKILL.md` | `L82-95`（`#3`） | `L82-87` は 3 節後半 | `L88-99`（4. 完了後修正） |
| `aico-ticket-close/SKILL.md` | `L49-52`（`#19`） | 子の結果確認・完了更新 | `L56-58`（`pr-only` 取り込み・競合） |
| `aico-ticket-close/SKILL.md` | `L65`（`#20`） | `updated` 競合解消 | `L56`（`pr-only`）・`L71`（`local-update`） |
| `aico-ticket-cancel/SKILL.md` | `L59-69`（`#6`） | `L59` は `pr-only` | `L61-70`（`local-update` 統合ブランチ側） |
| `aico-ticket-cancel/SKILL.md` | `L54-57`（`#18`） | `local-update`・成果物取消 | `L59`（`pr-only` 取り込み・競合） |
| `aico-ticket-cancel/SKILL.md` | `L62`（`#20`） | 空行 | `L63-64`（リンク切れ修正） |
| `aico-discuss/SKILL.md` | `L17`（`#7`） | 空行 | `L18`（前提条件） |
| `aico-ticket-status/SKILL.md` | `L47`（`#9`・`#21`） | 空行 | `L46`（読み替え） |
| `aico-ticket-implement/SKILL.md` | `L22`（`#10`） | 空行 | `L23-29`（手順 1〜5） |
| `aico-create-adr/SKILL.md` | `L35-45`（`#11`） | `L35` は一覧再生成、`L36` 空行 | `L37-47`（先行統合節） |
| `aico-archive.md` | `L49-52`（`#14`） | `L50` 空行、`L51` 直し方導入 | `L48-49`・`L59-60` |
| `aico-archive.md` | `L53-57`（`#17`・`#20`） | `L56` 空行、`L57` 見出し | `L53-55`（直し方）、`L37`（統合済み確認） |
| `docs/04.user-guide/04.user-guide.md` | `L84`（`#13`・`#21`） | コードブロック閉じ行 | `L86`（マージ時の注意点）・`L87`（`pr-only`） |

### 2. 必須オプション説明の誤記

- `notes/001-gap-analysis.md` §3（`test_skill_command_examples_include_required_options` 行）に「`#6（--ticket）・#15（--file）等のコード例は必須オプションを 1 行に収める`」とある。  
  実物の `argparse` 定義では、`update_changed_files.py` の `--ticket` は `default=None` の任意オプションである（`required=True` は `update_frontmatter.py` の `--file` のみ）。

**推奨修正**：

- 上記表のとおり引用行番号を実物に合わせ、`#6` の `--ticket` 記述を「統合ブランチ上で自動特定できないため指定が必要（argparse 上は任意オプション）」へ訂正する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-01）
- **理由**：調査メモの引用行番号と `update_changed_files.py` `--ticket` の必須オプション説明の誤記を実物に合わせて正確に訂正するため。

## 修正内容

- `notes/001-gap-analysis.md` に登場するすべてのファイル名・行番号参照（指摘 27 箇所および §1・§3・§4 の追加参照すべて）を実物ファイルと Python スクリプトで機械照合し、空行・別項目へのズレを 0 件に修正した。
- `notes/001-gap-analysis.md` §3 の `test_skill_command_examples_include_required_options` 行について、`update_changed_files.py` の `--ticket` は `argparse` 上は `default=None` の任意オプション（L45）であり統合ブランチ上で自動特定できないため指定が必要である旨へ訂正し、`required=True` は `update_frontmatter.py` の `--file`（L66）であることを明記した。
- `update_frontmatter.py --set updated=now` で `notes/001-gap-analysis.md` の `updated` を最新日時（`2027-01-01 22:18:38`）へ更新した。
- **差し戻し対応（2027-01-01）**：`notes/001-gap-analysis.md` §3・§4 および `plan.md` §3 の実物行番号不一致 4 点（`tests/test_user_guide.py`：`482, 540, 549` → `484, 537, 542, 547`、`180-185` → `181-185`、`1640-1683` → `1640-1689`、`update_changed_files.py`：`L45` → `L46`、`update_frontmatter.py`：`L66` → `L68`）を実物照合して訂正し、`001-gap-analysis.md` の `updated` を更新した。
- 関連コミット：作業ブランチ未コミット（再確認後にコミット予定）

## 独立再確認結果

- **判定**：差し戻し（`status: in-progress` 維持）
- **確認結果**：
  - 当初指摘された 27 箇所の引用行番号および `update_changed_files.py --ticket` の必須オプション説明（`argparse` 上は `default=None` の任意オプション）は、すべて正しく訂正されたことを実物照合で確認した。
  - ただし修正報告の「§1・§3・§4 の追加参照すべてを機械照合し、空行・別項目へのズレを 0 件に修正した」に反し、[001-gap-analysis.md](../../notes/001-gap-analysis.md) §3（および [plan.md](../../plan.md) §3）に以下の実物不一致が残存している。
  - **`#18` の `SHARED_RULES` 行番号（`001-gap-analysis.md` §3 `test_step_numbers_point_to_the_intended_steps` 行・`plan.md:71`）**：記載の `tests/test_user_guide.py:482, 540, 549` について、実物は `L482` が `aico-ticket-close`、`L540` が前ルール末尾の閉じ括弧 `),`、`L549` が `SPEC_BRANCHING`（`docs/03.spec/04.branching.md`）である。  
    `aico-ticket-cancel` の `pr-only` 5 スペースインデント正規表現は `L484`・`L537`、`aico-ticket-cancel` の先行文言は `L542`・`L547`（`SPEC_BRANCHING` は `L543`・`L549`、`SPEC_SKILLS` は `L550-551`）へ訂正すること。
  - **スクリプト引数定義の行番号（`001-gap-analysis.md` §3 `test_skill_command_examples_include_required_options` 行）**：`update_changed_files.py` の `--ticket` 定義行は `L45`（`ArgumentParser(...)`）ではなく `L46`、`update_frontmatter.py` の `--file` 定義行は `L66`（`def main() -> int:`）ではなく `L68` である。
  - **範囲の軽微なズレ**：`plan.md:71` の `1640-1683` は assertion 本体（`L1684-1689`）を含んでおらず `1640-1689` が正確である（`001-gap-analysis.md` §3 は `1640-1689` で正しい）。  
    また `001-gap-analysis.md` §3・`plan.md:67` の `tests/test_user_guide.py:180-185` の `L180` は前ルールの閉じ括弧 `),` であり、該当ルールは `L181-185` である。
- **差し戻し理由**：実装フェーズで誤った行番号（特に `aico-ticket-close` の `L482` や `SPEC_BRANCHING` の `L549`）を参照して誤編集するおそれがあるため、上記 4 点を実物行番号へ訂正するまで `in-progress` を維持する。
- **実行環境**：Linux / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）は未確認、模擬リポジトリおよび自動テスト実行（planning 成果物の静的事前照合のため対象外）

### round2 再確認（2027-01-01）

- **判定**：解消（`status: done`）
- **確認結果**：差し戻し理由 4 点をすべて実物照合し、解消を確認した。
  - [001-gap-analysis.md](../../notes/001-gap-analysis.md) §3（`test_step_numbers_point_to_the_intended_steps` 行）・§4（`#18`）および [plan.md](../../plan.md) §3 の `#18` `SHARED_RULES` 行番号が `tests/test_user_guide.py` の `L484`・`L537`・`L542`・`L547` へ訂正され、`plan.md` §3 の範囲も `L1640-1689`（`L1670` 含む）へ訂正されていることを確認した。
  - [001-gap-analysis.md](../../notes/001-gap-analysis.md) §3（`test_template_agents_md_describes_both_policies` 行）および [plan.md](../../plan.md) §3 の `SHARED_RULES` 行番号が `tests/test_user_guide.py` の `L181-185` へ訂正されていることを確認した。
  - [001-gap-analysis.md](../../notes/001-gap-analysis.md) §3（`test_skill_command_examples_include_required_options` 行）の定義行番号が `template/management/scripts/update_changed_files.py` の `L46`（`--ticket`）および `template/management/scripts/update_frontmatter.py` の `L68`（`--file`）へ訂正されていることを確認した。
- **実行環境**：Linux / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）は未確認、模擬リポジトリおよび自動テスト実行（planning 成果物の静的事前照合のため対象外）
