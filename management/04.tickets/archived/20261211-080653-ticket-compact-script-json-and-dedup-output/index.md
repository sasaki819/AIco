---
id: 20261211-080653-ticket-compact-script-json-and-dedup-output
title: スクリプト --json 出力のコンパクト化と二重・全件出力のスリム化
status: done
created: 2026-12-11 08:06:53
updated: 2026-12-15 13:04:06
phase: closing
phase_status: done
branch: feature/20261211-080653-ticket-compact-script-json-and-dedup-output
parent: null
children: []
discussions:
  - 20261208-135810-discussion-context-window-and-subagent-usage
adrs:
  - 20261211-080644-adr-context-optimization-and-subagent-policy
---

# スクリプト --json 出力のコンパクト化と二重・全件出力のスリム化

## 概要

管理スクリプトの `--json` 出力によるツール実行履歴の圧迫を解消する。  
`_lib/cli.py` の 1 行コンパクト JSON 化と、主要スクリプトの二重出力・全件展開のスリム化を実施する。

## AC（受け入れ条件）

* [x] `_lib/cli.py` の `--json` 出力が既定で 1 行コンパクト JSON となり、人間向けの整形出力オプション（`--pretty` 等）が追加されていること
* [x] `doctor.py --json` の二重出力（`checks` と `warnings`/`errors`）および初期 `worker_models` 未設定の大量 `WARN` が整理・集約されていること
* [x] `sync_agents.py`・`update_changed_files.py`・`update_frontmatter.py` の重複フィールドや不要な全件展開が簡素化されていること
* [x] 関連仕様書（`docs/03.spec/07.scripts.md` 等）が更新され、`python3 -m unittest discover -s tests -v` が全件通過すること

## DoR（着手合意）

* **任せる範囲**：対象スクリプトの JSON スキーマとテスト依存の調査、スリム化仕様の設計・実装・検証
* **未決事項**：チケット 2 との直列実施順は解消済み（マージ完了）。各スクリプトの省略項目とオプション設計は次工程 plan で合意する
* **着手合意**：合意済み（2026-12-14）

## 現在地

* **状況**：完了確定済み（`done / closing / done`、作業ブランチでのコミット・`main` マージ待ち）
* **ブロッカー（確認待ち）**：なし（コミット・マージ方法の選択待ち）
* **次に取る行動**：作業ブランチの変更をコミットし、`main` へマージしてローカルブランチ削除・一覧再生成・`origin/main` へプッシュする

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/03.spec/08.adoption-and-migration.md` |
| `M` | `installer/install.py` |
| `M` | `installer/upgrade.py` |
| `M` | `template/management/scripts/_lib/cli.py` |
| `M` | `template/management/scripts/_lib/manifest.py` |
| `M` | `template/management/scripts/archive_record.py` |
| `M` | `template/management/scripts/create_adr.py` |
| `M` | `template/management/scripts/create_discussion.py` |
| `M` | `template/management/scripts/create_review_finding.py` |
| `M` | `template/management/scripts/create_runbook.py` |
| `M` | `template/management/scripts/create_runbook_record.py` |
| `M` | `template/management/scripts/create_ticket.py` |
| `M` | `template/management/scripts/create_ticket_note.py` |
| `M` | `template/management/scripts/doctor.py` |
| `M` | `template/management/scripts/init.py` |
| `M` | `template/management/scripts/rebuild_indexes.py` |
| `M` | `template/management/scripts/record_review_run.py` |
| `M` | `template/management/scripts/sync_agents.py` |
| `M` | `template/management/scripts/ticket_status.py` |
| `M` | `template/management/scripts/update.py` |
| `M` | `template/management/scripts/update_changed_files.py` |
| `M` | `template/management/scripts/update_frontmatter.py` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lib.py` |
| `M` | `tests/test_lifecycle.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：全 4 項目の AC を実装およびテスト・独立レビュー（設計 round1 再確認 4/4 解消、実装 round1 指摘 0 件）で確認済み。
  * AC 1（コンパクト JSON＋`--pretty`）：`_lib/cli.py`（`emit_result`・`run_cli`）および全 17 機能スクリプト全 22 呼出箇所・`init.py` 非対話判定・`update.py` 委譲転送・`installer/{install,upgrade}.py` を更新し、`tests/test_lib.py`（`TestCliEmitResult`）・`tests/test_daily_scripts.py`（`test_compact_json_and_pretty_output_including_errors`）・`tests/test_lifecycle.py`（`--init --pretty`・`update.py` 転送・エラー時出力）で検証済み。
  * AC 2（`doctor.py` 二重出力解消＋`worker_models` 集約）：`_lib/manifest.py` の初期未設定 WARN 1 件集約（ツール別内訳付き）および `doctor.py` の既定 `data.checks` 省略・非空時のみ `data.remediations` 出力・`--all-checks`・`upgrade.py` Step 5 連携を実装し、`tests/test_lib.py`（`TestManifestValidation`）・`tests/test_daily_scripts.py`・`tests/test_lifecycle.py`（`data.checks` 旧版互換フォールバック含む）で検証済み。
  * AC 3（更新系 3 スクリプトのスリム化）：`sync_agents.py`（`drift_count`/`changed_count`/`deleted_count`）・`update_changed_files.py`（4 キー固定 `counts`＋既定 `entries` 省略＋`--verbose`）・`update_frontmatter.py`（`updated_fields` スキーマ順差分・欠損キー `--set-null`・変更なし `{}`・双方向/`--supersedes`）を実装し、`tests/test_daily_scripts.py` で検証済み。
  * AC 4（仕様書更新・全件テスト通過）：仕様書更新後、Linux（`python3 -m unittest discover -s tests -v`：80/80 OK）、Windows 11 検証 VM 管理者権限（`uv run -m unittest discover -s tests -v`：80/80 OK）、同通常ユーザー権限（`gsudo -i Medium uv run -m unittest discover -s tests -v`：80 tests OK / skipped=19［すべて既知の `WinError 1314` シンボリックリンク作成権限不足］）の全件通過を確認済み。
* **未検証項目と人の判断結果**：実 TTY 接続下（`sys.stdin.isatty() == True`）での `init.py --pretty` 単独手動実行のみ未実施（コード条件 `and not args.pretty`・パイプ入力下非対話自動テスト・独立レビューで確認済み）。Windows 11 一般権限のシンボリックリンクスキップ 19 件は同環境管理者権限で全件通過確認済み。上記未検証項目をそのまま受け入れて完了確定する判断を人間が承認済み（2026-12-15）。
* **プロジェクト側設計書・仕様書の更新確認**：更新済み（[07.scripts.md](../../../../docs/03.spec/07.scripts.md)・[08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md)）。`docs/04.user-guide/` と `template/management/01.manual/` は矛盾なし・完全一致維持を確認済み（`tests/test_user_guide.py` 全件通過）。
* **ADR の要否判断**：新規 ADR 不要（既存の採用済み ADR [20261211-080644-adr-context-optimization-and-subagent-policy.md](../../../03.adr/20261211-080644-adr-context-optimization-and-subagent-policy.md) 方針 5 の実装であり、決定事項の変更はない）。
* **関連記録への導線確認**：確認済み（議事録 [20261208-135810-discussion-context-window-and-subagent-usage.md](../../../02.discussions/20261208-135810-discussion-context-window-and-subagent-usage.md)・ADR [20261211-080644-adr-context-optimization-and-subagent-policy.md](../../../03.adr/20261211-080644-adr-context-optimization-and-subagent-policy.md)・[review/index.md](review/index.md)・関連チケット 2 件の双方向参照とリンク整合、未解決レビュー指摘 0 件）。

## 親子チケット・関連

* 議事録：[20261208-135810-discussion-context-window-and-subagent-usage.md](../../../02.discussions/20261208-135810-discussion-context-window-and-subagent-usage.md)
* ADR：[20261211-080644-adr-context-optimization-and-subagent-policy.md](../../../03.adr/20261211-080644-adr-context-optimization-and-subagent-policy.md)
* 関連チケット（`sync_agents.py` 競合回避のため直列実施推奨）：[20261211-080653-ticket-write-markdown-references-and-dir-optional-skills](../20261211-080653-ticket-write-markdown-references-and-dir-optional-skills/index.md) / [20261211-080653-ticket-context-policy-subagent-and-session-reset](../20261211-080653-ticket-context-policy-subagent-and-session-reset/index.md)
