---
id: 20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence
title: 共存ファイルのマーカー外改行コードを保持し、CLAUDE.md をマーカー共存管理へ移行する
status: done
created: 2026-12-30 20:23:52
updated: 2027-01-01 03:58:40
phase: closing
phase_status: done
branch: feature/20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence
parent: null
children: []
discussions:
  - 20261230-181842-discussion-aico-non-interference-boundary-cleanup
adrs:
  - 20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence
---

# 共存ファイルのマーカー外改行コードを保持し、CLAUDE.md をマーカー共存管理へ移行する

## 概要

[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md) にもとづき、共存ファイル（`AGENTS.md`・`.gitattributes`・`CLAUDE.md`）のマーカー外改行コードを保持するよう修正し、`CLAUDE.md` を `sync_agents.py` によるマーカー共存管理へ移行する。  
既存の独自 `CLAUDE.md` を持つプロジェクトへ退避エラーなしで AIco を導入・更新でき、かつ `claude` 無効化時にも導入先本文を壊さず撤去できる状態を実現する。

## AC（受け入れ条件）

- [x] 1：`installer/install.py`・`installer/upgrade.py` が `AGENTS.md` およびルート `.gitattributes` へ追記・置換する際、マーカー外の改行コード（CRLF 等）を変更せず保持すること。
- [x] 2：Claude Code 実機において `<!-- AICO:BEGIN -->` / `@AGENTS.md` / `<!-- AICO:END -->` 形式で `@AGENTS.md` が展開されて読み込まれることを確認すること（展開されない場合は ADR 見直し条件に従い方針を再協議する）。
- [x] 3：`sync_agents.py`（`_lib/agents_sync.py`）が `claude` 有効時に `CLAUDE.md` をマーカー共存管理し、未存在時の新規作成・旧版 `@AGENTS.md` 1 行からの自動移行・既存独自 `CLAUDE.md` へのマーカー追記（改行コード保持）を行うこと。
- [x] 4：既存独自 `CLAUDE.md` のコードフェンス外に手書きの `@AGENTS.md` 行が既にある場合は、二重記載を避けて自動追記をスキップし案内すること。
- [x] 5：`claude` 無効化時、マーカー外が空であれば `CLAUDE.md` を削除し、マーカー外に本文があればマーカーブロックと連結空行のみ除去して本文と改行コードを保持し、マーカーを持たない独自 `CLAUDE.md` は保護すること。
- [x] 6：`CLAUDE.md` が非 UTF-8・マーカー破損・シンボリックリンク／ディレクトリの場合は fail-closed（`ERROR`）で停止し、`doctor.py`（Category 3・4・5）と `install.py`・`upgrade.py` の事前検証が新仕様と整合すること（ただし `claude` 無効化時のみ、マーカー破損は `ERROR` 停止とし、非 UTF-8・BOM・シンボリックリンク／ディレクトリは `claude` 未使用の導入先を止めない非干渉原則を優先して保護＋`WARN` とする［人間合意済み解釈］）。
- [x] 7：未使用の `template/CLAUDE.md` の扱いを整理し、確定した仕様に合わせてポリシー（`docs/02.policy/06.agent-and-skills.md`）、仕様書（`docs/03.spec/01.directory-and-naming.md`・`05.agent-config.md`・`07.scripts.md`・`08.adoption-and-migration.md`）、ユーザーガイド・マニュアルを更新すること。
- [x] 8：自動テストを更新・追加し、Linux および Windows 11（管理者／通常権限）で `python3 -m unittest discover -s tests -v` 全件通過と `tools/aico doctor --strict` 通過を確認すること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー（`installer/`）・ポリシー／仕様書／ガイド（`docs/`）・自動テスト（`tests/`）の調査・設計・実装・検証とする（同じファイルを変更するため、原則として [20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope](../20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/index.md) 統合後に着手する）。
- **未決事項**：次の点は `aico-ticket-plan` で確定する。
  - Claude Code 実機での `<!-- AICO:BEGIN -->` 直下 `@AGENTS.md` 展開検証結果
  - 既存独自 `CLAUDE.md` への追記位置（先頭か末尾か）および手書き `@AGENTS.md` 共存時の `doctor.py` / `sync_agents.py` の通知区分（`OK` / `WARN`）
  - 共存ファイル（`AGENTS.md`・`.gitattributes`・`CLAUDE.md`）のマーカー外改行コード保持ロジックを共通化する範囲（`installer/` の standalone 制約を考慮）
  - 未使用の `template/CLAUDE.md` を削除するかマーカー付き原本として活用するか
- **着手合意**：合意済み（2026-12-31）

## 現在地

- **状況**：完了（`status: done`・DoD 承認済み）
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：なし（`main` へ統合・一覧再生成済み）

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/02.policy/06.agent-and-skills.md` |
| `M` | `docs/02.policy/08.adoption-and-updates.md` |
| `M` | `docs/03.spec/01.directory-and-naming.md` |
| `M` | `docs/03.spec/05.agent-config.md` |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/03.spec/08.adoption-and-migration.md` |
| `M` | `docs/04.user-guide/01.getting-started.md` |
| `M` | `docs/04.user-guide/04.user-guide.md` |
| `M` | `installer/install.py` |
| `M` | `installer/upgrade.py` |
| `M` | `template/AGENTS.md` |
| `D` | `template/CLAUDE.md` |
| `M` | `template/management/01.manual/01.getting-started.md` |
| `M` | `template/management/01.manual/04.user-guide.md` |
| `M` | `template/management/scripts/_lib/agents_sync.py` |
| `M` | `template/management/scripts/_lib/fs.py` |
| `M` | `template/management/scripts/_lib/markers.py` |
| `M` | `template/management/scripts/doctor.py` |
| `M` | `template/management/scripts/init.py` |
| `M` | `template/management/scripts/sync_agents.py` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lib.py` |
| `M` | `tests/test_lifecycle.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：
  - AC 1（達成）：`installer/install.py`・`installer/upgrade.py` へ `\r\n|\n|\r` 厳密行分割・マーカー外改行コード保持・`AGENTS.md` マーカー前 BOM 保持・単独 CR 融合回避・マーカー単体純 CRLF 置換を実装し、`tests/test_lib.py`・`tests/test_lifecycle.py` で検証済み。
  - AC 2（達成）：2026-12-31 18:06 JST に `claude` CLI `2.1.358`（`--tools ""`）で陰性対照・末尾追記 LF・先頭追記 CRLF・`CLAUDE.local.md` 共存の 4 ケースを実行し、マーカー内 `@AGENTS.md` 展開を実証済み（[001-impact-analysis.md](notes/001-impact-analysis.md)）。
  - AC 3（達成）：`_lib/fs.py`（`preserve_eol`）・`_lib/markers.py`・`_lib/agents_sync.py` により `CLAUDE.md` の新規作成・旧版 `@AGENTS.md` 1 行移行・独自本文末尾追記（改行保持）を実装し、`tests/test_daily_scripts.py` で検証済み。
  - AC 4（達成）：`FENCE_RE`・HTML コメント除外・インデントコードブロック除外で手書き `@AGENTS.md` を検出し、自動追記スキップと `SyncPlan.notices` / `sync_agents.py`・`init.py` の `data["notices"]`・テキスト案内および `doctor --strict` 通過を実装・検証済み。
  - AC 5（達成）：`claude` 無効化時の 3 分岐（マーカー外空→削除、本文あり→ブロック＋連結空行のみ除去し本文・改行保持、マーカーなし独自→無警告保護）を実装し、単独 CR 往復一致を含め `tests/test_lib.py`・`tests/test_daily_scripts.py` で検証済み。
  - AC 6（達成）：`claude` 有効時の異常 fail-closed、`claude` 無効時の人間合意済み例外（マーカー破損 `ERROR`、非 UTF-8・BOM・symlink／dir 保護 `WARN`）、`doctor.py` Category 3・4・5 の重複なし分担、および `install.py`・`upgrade.py` 事前検証（`SLUG_RE`・`check_override_trailing` パリティ・`tools` 型検証含む）を実装・検証済み。
  - AC 7（達成）：未使用の `template/CLAUDE.md` を削除し、`template/AGENTS.md`・`docs/02.policy/{06,08}*.md`・`docs/03.spec/{01,05,07,08}*.md`・`docs/04.user-guide/{01,04}*.md`・`template/management/01.manual/{01,04}*.md`（バイト完全一致）を更新し、`tests/test_user_guide.py` 全 30 件通過を確認済み。
  - AC 8（達成）：最終修正後に Linux（`GIT_EDITOR=true python3 -m unittest discover -s tests -v`：292 件 OK）、Windows 11 管理者権限（292 件 OK）、Windows 11 通常権限 `gsudo -i Medium`（292 件 OK・skipped=40、作業ツリークリーン復元済み）、`./tools/aico doctor --strict`（`ok: 9, warn: 0, error: 0`）、および独立レビュー（計画 5 件・実装 3 件すべて `done`）を通過済み。
- **未検証項目と人の判断結果**：なし
- **プロジェクト側設計書・仕様書の更新確認**：確認済み（`docs/02.policy/{06,08}*.md`・`docs/03.spec/{01,05,07,08}*.md`・`docs/04.user-guide/{01,04}*.md`・`template/management/01.manual/{01,04}*.md`・`template/AGENTS.md` 更新および `template/CLAUDE.md` 削除完了、`diff -rq` 差分 0・`tests/test_user_guide.py` 30 件 OK）。
- **ADR の要否判断**：不要（起票前に確定済みの [20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md) に沿った実装であり、新たな方針変更は生じていない）。
- **関連記録への導線確認**：確認済み（議事録・関連 ADR・先行チケット・調査メモ・計画書・レビュー記録への相対リンク整合を `doctor.py --strict` で確認済み）。

## 親子チケット・関連

- 議事録：[20261230-181842-discussion-aico-non-interference-boundary-cleanup](../../02.discussions/20261230-181842-discussion-aico-non-interference-boundary-cleanup.md)
- 関連 ADR：[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md)
- 先行推奨チケット：[20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope](../20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/index.md)
