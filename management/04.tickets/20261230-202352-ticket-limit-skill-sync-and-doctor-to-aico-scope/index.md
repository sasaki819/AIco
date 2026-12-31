---
id: 20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope
title: 独自スキル・他ツール指示ファイル・管理ルート任意領域への干渉を撤去し aico-* 管理範囲へ限定する
status: done
created: 2026-12-30 20:23:52
updated: 2026-12-31 14:51:46
phase: closing
phase_status: done
branch: feature/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope
parent: null
children: []
discussions:
  - 20261230-181842-discussion-aico-non-interference-boundary-cleanup
adrs:
  - 20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence
---

# 独自スキル・他ツール指示ファイル・管理ルート任意領域への干渉を撤去し aico-* 管理範囲へ限定する

## 概要

[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md) にもとづき、AIco 管轄外資材（導入先独自スキル・他ツール既定指示ファイル・管理ルート配下の任意領域）への過剰な同期・削除・診断介入を撤去する。  
スキル同期・削除・検査をすべて `aico-*` 限定へ統一し、`agents/`・`install.py`・`upgrade.py` と一貫した非干渉境界へ戻す。

## AC（受け入れ条件）

- [x] 1：`sync_agents.py`（`_lib/agents_sync.py`）のスキルミラー同期・孤児削除・空ディレクトリ掃除・ツール無効化時の削除が `aico-*` スキルのみを対象とし、`.agents/skills/`・`.claude/skills/`・`.github/skills/` 配下の非 `aico-*` 独自スキルを書き換えも削除もしないこと。
- [x] 2：独自スキル読込不可時の退避処理（`plan.unsynced`）および関連する独自スキル同期テストを撤去すること。
- [x] 3：`doctor.py` によるスキル配下 `scripts/` および禁止拡張子検査（Category 3）、`SKILL.md` 規約・エンコーディング・frontmatter 検査（Category 4）、`AICO:OVERRIDE` マーカー検査（Category 5）が `aico-*` スキルのみを対象とし、非 `aico-*` 独自スキル（画像・Shift_JIS・`scripts/`・複雑な YAML を含む場合）でエラーも警告も出ないこと。
- [x] 4：既存導入先向け移行対応として、`tools/aico update` 時に `.agents/skills/` と同期先（`.claude/skills/`・`.github/skills/`）の両方に存在する非 `aico-*` スキルを自動削除せず一度だけ検出し、各自管理への移行案内を出力すること（`doctor.py` の常時警告にはしないこと）。
- [x] 5：`doctor.py` Category 3 で `GEMINI.md`・`.github/copilot-instructions.md` の存在のみを理由とする `WARN` を撤廃すること。
- [x] 6：チケット配下の `artifacts/` や Runbook 添付物など、導入先へ運用を委ねた管理ルート配下の任意領域にある `.md` ファイルを `doctor.py` Category 6・7 の検査対象外とすること。
- [x] 7：確定した仕様に合わせてポリシー（`docs/02.policy/06.agent-and-skills.md`・`07.script-policy.md`）、仕様書（`docs/03.spec/01.directory-and-naming.md`・`05.agent-config.md`・`06.skills.md`・`07.scripts.md`・`08.adoption-and-migration.md`）、ユーザーガイド・マニュアル（`docs/04.user-guide/`・`template/management/01.manual/`）を更新すること。
- [x] 8：自動テストを更新・追加し、Linux および Windows 11（管理者／通常権限）で `python3 -m unittest discover -s tests -v` 全件通過と `tools/aico doctor --strict` 通過を確認すること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー（`installer/`）・ポリシー／仕様書／ガイド（`docs/`）・自動テスト（`tests/`）の調査・設計・実装・検証とする。
- **未決事項**：次の点は `aico-ticket-plan` で確定する。
  - `tools/aico update` 時の既存独自スキルコピー移行案内の実装方式（マイグレーションスクリプト／`upgrade.py` 検出出力）
  - `management/` 配下で `doctor.py` Category 6・7 から除外する任意領域の厳密な対象一覧（チケット `artifacts/`・Runbook 添付物・`management/custom/` 直下等）と、`archive_record.py` のリンク書換時に非 UTF-8 ファイルへ遭遇した場合の扱い
- **着手合意**：合意済み（2026-12-30）

## 現在地

- **状況**：完了（DoD 人間承認済み・`status: done` 確定）
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：`main` へ統合し一覧を再生成する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/02.policy/06.agent-and-skills.md` |
| `M` | `docs/02.policy/07.script-policy.md` |
| `M` | `docs/03.spec/01.directory-and-naming.md` |
| `M` | `docs/03.spec/02.records-and-templates.md` |
| `M` | `docs/03.spec/05.agent-config.md` |
| `M` | `docs/03.spec/06.skills.md` |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/03.spec/08.adoption-and-migration.md` |
| `M` | `docs/04.user-guide/04.user-guide.md` |
| `M` | `installer/upgrade.py` |
| `M` | `template/management/01.manual/04.user-guide.md` |
| `M` | `template/management/scripts/_lib/agents_sync.py` |
| `M` | `template/management/scripts/_lib/indexes.py` |
| `M` | `template/management/scripts/_lib/markdown_links.py` |
| `M` | `template/management/scripts/_lib/validation.py` |
| `M` | `template/management/scripts/doctor.py` |
| `M` | `template/management/scripts/sync_agents.py` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lib.py` |
| `M` | `tests/test_lifecycle.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：
  - AC 1〜6：`template/management/scripts/`（`_lib/agents_sync.py`・`sync_agents.py`・`_lib/validation.py`・`_lib/markdown_links.py`・`_lib/indexes.py`・`doctor.py`）および `installer/upgrade.py` の実装と、`tests/test_daily_scripts.py`・`tests/test_lib.py`・`tests/test_lifecycle.py` の回帰テスト、ならびに独立計画レビュー（7 件全 `done`）・独立実装レビュー（7 件全 `done`）で全項目達成を確認した。
  - AC 7：`docs/02.policy/`（2 ファイル）・`docs/03.spec/`（6 ファイル）・`docs/04.user-guide/04.user-guide.md` および `template/management/01.manual/04.user-guide.md` を更新し、`tests/test_user_guide.py`（30/30 OK）でバイト完全一致および記述整合を確認した。
  - AC 8：Linux（Python 3.14.4、`GIT_EDITOR=true` で 278/278 OK）・Windows 11 管理者権限（Python 3.11.18、278/278 OK）・Windows 11 通常権限（`gsudo -i Medium` / `Medium Mandatory Level`、278 件中失敗 0・symlink 権限制約の所定スキップ 36 件）の全自動テスト通過、および Linux・Windows 11 双方で `tools/aico doctor --strict` 通過（`OK=9, WARN=0, ERROR=0`）を確認した。
- **未検証項目と人の判断結果**：
  - AC 外の補足として、Windows ジャンクション（`Path.is_junction`）および各 AI ツール実機動作確認は未実施である（2026-12-31 人間承認済み・受け入れて完了確定）。
  - round3 修正は仕様書 `docs/03.spec/07.scripts.md` 追記のみでコード・テスト無変更のため、278 件全テストは round2 修正後の同一コードで実施済みである（round3 後は `test_user_guide.py` 30/30・`test_daily_scripts.py -k symlink` 6/6・`doctor --strict` を再確認済み）。
- **プロジェクト側設計書・仕様書の更新確認**：更新済み（`docs/02.policy/06.agent-and-skills.md`・`07.script-policy.md`、`docs/03.spec/01`, `02`, `05`, `06`, `07`, `08`、`docs/04.user-guide/04.user-guide.md`、`template/management/01.manual/04.user-guide.md`）。
- **ADR の要否判断**：本方針変更の根拠として [20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md)（`accepted`）を作成・紐づけ済み。
- **関連記録への導線確認**：確認済み（議事録・ADR・後続 T2 チケット・中止旧チケット 2 件への相対リンク、および `tools/aico doctor --strict` によるリンク切れ 0 件を確認済み）。

## 親子チケット・関連

- 議事録：[20261230-181842-discussion-aico-non-interference-boundary-cleanup](../../02.discussions/20261230-181842-discussion-aico-non-interference-boundary-cleanup.md)
- 関連 ADR：[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md)
- 対となる後続チケット：[20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence](../20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence/index.md)
- 中止した旧チケット：[20261229-161847-ticket-mirror-all-custom-skill-files](../20261229-161847-ticket-mirror-all-custom-skill-files/index.md) / [20261229-135147-ticket-bundle-yaml-parser-for-skill-check](../20261229-135147-ticket-bundle-yaml-parser-for-skill-check/index.md)
