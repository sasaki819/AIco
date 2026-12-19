---
id: 20261204-220008-ticket-skill-project-override-overlay
title: スキル別プロジェクト固有オーバーレイ自動注入機構の導入
status: done
created: 2026-12-04 22:00:08
updated: 2026-12-06 09:36:48
phase: closing
phase_status: done
branch: feature/20261204-220008-ticket-skill-project-override-overlay
parent: null
children: []
discussions:
  - 20261204-124630-discussion-skill-customization-and-write-markdown
adrs:
  - 20261204-215304-adr-skill-customization-and-optional-skills
---

# スキル別プロジェクト固有オーバーレイ自動注入機構の導入

## 概要

ADR（`20261204-215304-adr-skill-customization-and-optional-skills`）にもとづき、AIco 由来領域（`.agents/skills/aico-*`）を直接改造せずに、スキル単位でプロジェクト固有の追記・上書きルール（GitHub Issues 運用強制、独自 ADR 基準、レビュー使用モデル／独自サブエージェント委譲指定など）を適用できるオーバーレイ自動注入機構を導入する。

## AC（受け入れ条件）

* [x] 導入先が `<management_root>/custom/skills/<skill-name>.md` へ配置したスキル別オーバーレイを、`sync_agents.py` が対応する `.agents/skills/<skill-name>/SKILL.md` の専用マーカー領域（`<!-- AICO:OVERRIDE:BEGIN -->` 〜 `<!-- AICO:OVERRIDE:END -->`）へ自動注入し、有効な全ツール同期先（`.claude/skills/`・`.github/skills/`）へ反映できること
* [x] オーバーレイが存在しないスキルにはマーカー領域を追加せず、削除されたオーバーレイは次回の `sync_agents.py` 実行時に `SKILL.md` からクリーンに除去されること（べき等性および `--dry-run` 対応を含む）
* [x] `installer/upgrade.py` が `<management_root>/custom/skills/` をプロジェクト固有領域として保護し、スキル原本の差し替え後にオーバーレイを再注入して設定を維持できること
* [x] `doctor.py` がオーバーレイ注入のドリフト（未同期・マーカー破損・存在しないまたは `optional_skills` で無効化されたスキル名向けオーバーレイ配置の警告等）を検知できること
* [x] 仕様書（`docs/03.spec/`）およびユーザーガイド（`docs/04.user-guide/`・`template/management/01.manual/`）に、オーバーレイの記述例（GitHub Issues 連携・ADR 基準・レビュー時の独自サブエージェント委譲を含む）が整備されていること
* [x] 単体・結合・アップグレードテストが追加され、`python3 -m unittest discover -s tests -v` が全件通過すること

## DoR（着手合意）

* **任せる範囲**：配布原本（`template/`・`installer/`・`docs/`・`tests/`）の設計・実装・テスト（ルート直下の運営領域への自己適用はリリース工程で行う）
* **未決事項**：
  * マーカー未配置の原本 `SKILL.md` に対する注入位置（末尾付与）と改行正規化の細部（計画フェーズで合意）
  * 存在しないスキル名や無効化済みオプショナルスキルに対応するオーバーレイが置かれている場合の `doctor.py` 判定レベル（`WARN` 想定、計画フェーズで合意）
* **着手合意**：合意済み（2026-12-05、人間承認）

## 現在地

* **状況**：作業ブランチ側の完了確定済み（`status: done` / `closing / done`、AC 全 6 件達成・全 52 テスト通過・`doctor.py` OK=9/WARN=0/ERROR=0）
* **ブロッカー（確認待ち）**：なし
* **次に取る行動**：作業ブランチの変更をコミットし、必要に応じて `aico-ticket-pr` で PR 文面を作成して統合ブランチへ反映後、統合ブランチ側で `rebuild_indexes.py` を実行する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/03.spec/01.directory-and-naming.md` |
| `M` | `docs/03.spec/05.agent-config.md` |
| `M` | `docs/03.spec/06.skills.md` |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/03.spec/08.adoption-and-migration.md` |
| `M` | `docs/04.user-guide/03.cheatsheet.md` |
| `M` | `docs/04.user-guide/04.user-guide.md` |
| `M` | `installer/upgrade.py` |
| `M` | `template/AGENTS.md` |
| `M` | `template/management/01.manual/03.cheatsheet.md` |
| `M` | `template/management/01.manual/04.user-guide.md` |
| `M` | `template/management/scripts/_lib/agents_sync.py` |
| `M` | `template/management/scripts/_lib/markers.py` |
| `M` | `template/management/scripts/doctor.py` |
| `M` | `template/management/scripts/sync_agents.py` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lib.py` |
| `M` | `tests/test_lifecycle.py` |
| `M` | `tests/test_user_guide.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：
  * AC-1（自動注入・全ツールミラー反映）：`markers.py`・`agents_sync.py`・`sync_agents.py` で実装し、`tests/test_daily_scripts.py` で自動注入と `.claude/skills/`・`.github/skills/` ミラー反映を検証済み。
  * AC-2（無付与・クリーン除去・べき等性・`--dry-run`）：`markers.py`（`upsert_override_block` / `remove_override_block` / `trim_override_body`）および `agents_sync.py` で実装し、`tests/test_lib.py`・`tests/test_daily_scripts.py` で未配置無付与・削除／空時クリーン除去・BOM 正規化・`--dry-run`・`--check` べき等性を検証済み。
  * AC-3（`upgrade.py` 保護・再注入・fail-closed）：`installer/upgrade.py` で `custom/skills/` 保護・Step 1 事前 fail-closed 検証・Step 2b ベース比較・Step 4 再注入を実装し、`tests/test_lifecycle.py` で検証済み。
  * AC-4（`doctor.py` 検知）：`doctor.py` Category 4 非中断診断・Category 5 全 `SKILL.md` マーカー個別検証・Category 6/7 論理パス除外を実装し、`tests/test_daily_scripts.py` で検証済み。
  * AC-5（仕様書・ガイド整備）：`docs/03.spec/` 5 ファイル・`docs/04.user-guide/` 2 ファイル・`template/management/01.manual/` 2 ファイル（完全一致）・`template/AGENTS.md` へ記述例 3 種（GitHub Issues 連携・ADR 起票基準・レビュー委譲先／独自サブエージェント）を整備し、`tests/test_user_guide.py` で検証済み。
  * AC-6（自動テスト全件通過）：Linux / Python 3.14.4 にて `python3 -m unittest discover -s tests -v` 全 52 件 OK、`uv run management/scripts/doctor.py --json` OK=9 / WARN=0 / ERROR=0（設計レビュー 6 件・実装レビュー 5 件すべて独立再確認 `done`）。
* **未検証項目と人の判断結果**：Windows 実機環境での動作確認（シンボリックリンク権限・改行コード含む）は本環境（Linux）のため未実施。未検証事項を受け入れて本チケットを完了確定する判断を人間が承認済み（2026-12-06）。
* **プロジェクト側設計書・仕様書の更新確認**：更新済み（`docs/03.spec/01.directory-and-naming.md`, `05.agent-config.md`, `06.skills.md`, `07.scripts.md`, `08.adoption-and-migration.md`、および `docs/04.user-guide/`・`template/management/01.manual/` 同期確認済み）。
* **ADR の要否判断**：対応済み（[20261204-215304-adr-skill-customization-and-optional-skills.md](../../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md) に準拠しており追加 ADR は不要）。
* **関連記録への導線確認**：確認済み（議事録 `20261204-124630`・ADR `20261204-215304`・先行関連チケット `20261204-220008-ticket-optional-skills-and-write-markdown`・`review/index.md` への相対リンクおよび実在を確認、未解決指摘 0 件）。

## 親子チケット・関連

* 議事録：[20261204-124630-discussion-skill-customization-and-write-markdown.md](../../../02.discussions/20261204-124630-discussion-skill-customization-and-write-markdown.md)
* ADR：[20261204-215304-adr-skill-customization-and-optional-skills.md](../../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)
* 先行関連チケット：[20261204-220008-ticket-optional-skills-and-write-markdown](../20261204-220008-ticket-optional-skills-and-write-markdown/index.md)
