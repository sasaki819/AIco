---
id: 001-impact-analysis
title: 影響箇所・移行方式・テスト変更の調査メモ
created: 2026-12-30 22:19:17
updated: 2026-12-30 22:19:17
---

# 影響箇所・移行方式・テスト変更の調査メモ

## 概要

[20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope](../index.md) の計画策定にあたり、コード・インストーラー・テスト・文書の影響箇所と未決事項 2 点の技術比較を整理した。

## 内容

### 1. コード変更箇所（`template/management/scripts/`）

| ファイル | 対象箇所 | 変更内容 |
| :--- | :--- | :--- |
| `_lib/agents_sync.py` | `SyncPlan.unsynced` (L50-51)・`apply_sync` (L1103, L1154)・`check_sync_drift` (L1171)・`diagnose_sync` (L1178-1179) | `plan.unsynced` フィールドおよび参照・docstring を撤去する |
| `_lib/agents_sync.py` | `iter_skill_files` (L647-654)・`_plan_skills_and_overlays` (L675-685, L725-775, L798-820) | `.agents/skills/` の走査を `aico-*` 実ディレクトリ配下に限定し、コアスキル `SKILL.md`（L801）へも `not dst_md.is_symlink()` ガードを追加し、読込不可ファイルは初期走査で番兵を保持して最終 `effective_skills` 確定後にトップレベル `SKILL.md` のみ `skill_md_errors`・それ以外（ネスト `SKILL.md` 含む）を `errors` へ計上する |
| `_lib/agents_sync.py` | `_plan_skills_mirror_from_map` (L838-869) | 同期先ルートが symlink／通常ファイルなら `plan.errors` で fail-closed 停止し、ディレクトリ配下の孤児削除・空ディレクトリ掃除は `aico-*` 配下に限定する（破損 symlink・同名通常ファイル含む） |
| `_lib/agents_sync.py` | `_plan_remove_tree` (L873-887)・`plan_sync` (L922-942)・`apply_sync` (L1129-1142) | ツール無効化時は同期先ルートが symlink／通常ファイルなら保護し、ディレクトリなら `aico-*` のみ削除して削除が発生した結果空になった親ディレクトリのみ `rmdir()` する（`delete_dirs` 後の親掃除も揃える） |
| `sync_agents.py` | L75-76 | `elif plan.unsynced:` 分岐を削除する |
| `doctor.py` | L27, L31, `_sync_error_remediation` (L280-296), Category 3 (L528-537, L549-568), Category 4 (L768-833), Category 5 (L937-953) | ・`GEMINI.md`・`.github/copilot-instructions.md` 存在 `WARN` を削除する<br>・`.agents/skills/` 自体が symlink ならスキップし、`scripts/` 混入・`SKILL.md` 規約／frontmatter・`AICO:OVERRIDE` マーカー検査を `aico-*` 実ディレクトリ限定とする（`aico-*` 配下の symlink は検知対象に含める）<br>・非トップ `SKILL.md` 検査ループと独自スキル向け `NO_FRONTMATTER` / 複雑 YAML `WARN` 分岐を撤去し、`_sync_error_remediation` へ `.agents/skills/aico-` 読込不可案内を追加する |
| `_lib/validation.py`・`doctor.py`・`_lib/markdown_links.py` | 論理パス分類ヘルパー新設・`doctor.py` Cat 6/7 (L966-988, L1217-1236, L1337-1348)・`plan_link_rewrites_for_move` (L241-326) | `resolve()` 前の論理相対パスのみで判定する管理対象 `.md` ヘルパーを共通化し、`doctor.py` Cat 6/7 と `archive_record.py` のリンク書換対象を管理対象 `.md` へ限定する |

### 2. 未決事項の技術比較

#### 未決事項 1：`tools/aico update` 時の既存独自スキルコピー移行案内

現行の `installer/migrations/` は `apply()` から `warnings` を返す契約がなく、`_resolve_migration_chain()` (`upgrade.py:1064-1132`) が `current_ver` 始点の厳密な連結 BFS を行うため、単一ファイル追加では旧版からのジャンプ更新で `UpgradeError` 停止する。

| 案 | 概要 | 評価 |
| :--- | :--- | :--- |
| **方式 A：マイグレーションスクリプト** | `installer/migrations/` に移行スクリプトを追加する | 契約拡張・連結経路改造が必要で保守コストが高く、ファイル無変換の案内用途に不向きである |
| **方式 B：`upgrade.py` 本体で検出・`warnings` 出力（採用案）** | `LAST_CUSTOM_SKILL_SYNC_VERSION = (0, 5, 1)` とし、`cur_t <= (0, 5, 1) < tgt_t` の初回更新時（Step 2 開始前・`--dry-run` 含む）に、ツール有効／無効にかかわらず実在する `.agents/skills`・`.claude/skills`・`.github/skills` と直下の非 `aico-*` 実ディレクトリ（すべて `is_dir() and not is_symlink()`）を照合し、1 スキル 1 件で移行案内文を含む `warnings` を出力する（`UpgradeError` へも `warnings` を保持し Step 4/5 失敗時の `except UpgradeError` でも JSON・テキスト双方へ出力する） | ・次期リリース番号（`0.6.0` / `1.0.0` 等）に依存しない<br>・`--json` / `--pretty`（正常時 `status: "warn"`・終了コード `0`、Step 4/5 失敗時も `warnings` 配列へ収録）で欠落なく取得でき、案内が永久に失われない<br>・導入先の symlink 管理を誤検知せず、同版再実行・次版更新では再表示されない |

#### 未決事項 2：`doctor.py` Category 6・7 の除外範囲と `archive_record.py` の非 UTF-8 扱い

仕様書（`01`・`02`・`06` 章）では Runbook 実施記録の添付物に固定サブディレクトリ名がなく記録フォルダ直下へ配置可能と定義されているため、ブラックリスト方式は二重保守になる。  
また、現行 `detect_record_kind()`（`_lib/validation.py:230`）は先頭で `resolve()` を呼ぶため、任意領域内のシンボリックリンクを防ぐには `resolve()` 前の論理相対パスのみで分類する新ヘルパーが必要である。

| 対象 | 採用案（論理パス・ホワイトリスト方式） | 根拠・安全配慮 |
| :--- | :--- | :--- |
| **`doctor.py` Cat 6（UTF-8/LF）** | 論理相対パスで `custom/` を先行除外し、管理記録・一覧、`01.manual/**/*.md`、`templates/**/*.md` のみを `p.is_file() or p.is_symlink()` で走査対象とする | ・任意領域（`artifacts/`・Runbook 添付物・`custom/`・任意配置 `.md`）内のシンボリックリンクを含め完全に除外できる<br>・管理対象論理パス上のシンボリックリンクは破損・外部・内部を問わず通常ファイル違反（`ERROR`）として検知する |
| **`doctor.py` Cat 7（リンク・Markdown 構造）** | Cat 6 対象から `templates/**/*.md` を除いた範囲を対象とする | 現行の `templates/` 除外仕様を維持しつつ任意領域を一括除外できる |
| **`archive_record.py`（`_lib/markdown_links.py`）** | Cat 7 と同一の管理対象論理パス上の `not is_symlink()` な通常ファイルのみを書換対象とし、管理対象 `.md` の非 UTF-8 は従来どおり fail-closed で停止する | ・任意領域の非 UTF-8 クラッシュ・UTF-8 エビデンス改ざん・symlink 経由の重複 `LinkRewritePlan` 生成を同時に防げる<br>・任意領域内の相対リンクがアーカイブ時に自動追従しないトレードオフは仕様書へ明記する |

### 3. ドキュメント変更対象（T1 範囲のみ・T2 範囲は非変更）

- **ポリシー**：`docs/02.policy/06.agent-and-skills.md`（L40, L49-56）・`07.script-policy.md`（L36-37）
- **仕様書**：`docs/03.spec/01.directory-and-naming.md`（L26, L31, L108-109）・`02.records-and-templates.md`（L34, L208-209, L238-239）・`05.agent-config.md`（L19, L22, L55, L70, L76-77, L82-84）・`06.skills.md`（L17, L26, L86）・`07.scripts.md`（L37, L334, L344, L355-358, L361, L502-506, L521, L525-526, L590）・`08.adoption-and-migration.md`（L177-178, L252, L266, L268, L284）
- **ユーザーガイド・マニュアル（完全同一コピー維持）**：`docs/04.user-guide/04.user-guide.md`（L228）および `template/management/01.manual/04.user-guide.md`（L228）
- **変更対象外（T2 範囲）**：`CLAUDE.md` 独占・無効化削除記述、および `AGENTS.md`・`.gitattributes` のマーカー外改行コード保持に関する記述

### 4. テスト変更対象

- **`tests/test_daily_scripts.py`**：
  - 期待値変更：`test_sync_agents_and_doctor_all_categories`・`test_sync_agents_slim_json_schema`・`test_doctor_pr_mode_does_not_skip_other_categories`・`TestDoctorUnreadableFiles`（`_build`・`test_each_kind_of_file_is_named_and_the_rest_is_still_checked`・`test_other_problems_are_reported_together`）
  - 撤去／置換：`test_own_skill_left_unsynced_is_reported`（撤去）・`test_skill_md_that_is_not_synchronized_is_not_reported`（非 `aico-*` 非干渉および `aico-*` symlink 境界へ置換）
  - 新規追加：非 `aico-*` 独自スキル非干渉一式、`doctor` の非 `aico-*`／`GEMINI.md`／`.github/copilot-instructions.md`／任意領域（`artifacts/`・Runbook 添付物・`custom/`）完全通過、`archive_record.py` の任意領域非改ざん・非 UTF-8 耐性
- **`tests/test_lifecycle.py`**：
  - 期待値変更：`test_upgrade_preserves_assets_chains_migrations_and_enforces_guards`（L905）
  - 新規追加：`tools/aico update` の既存独自スキルコピー移行案内（`cur_t <= (0, 5, 1) < tgt_t` 条件・`--dry-run`・非削除・同版／次版非再発・片側のみ非表示）、ツール無効化時の非 `aico-*` 保護
- **`tests/test_lib.py`**：管理対象 `.md` 判定ヘルパー、`plan_link_rewrites_for_move` の任意領域除外・管理記録非 UTF-8 fail-closed、`iter_skill_files` / `plan_sync` の `aico-*` 限定化テストを追加する

## 結論・残件

- 未決事項 2 点は方式 B（`upgrade.py` 本体＋`cur_t <= (0, 5, 1) < tgt_t`）とホワイトリスト方式（共通管理対象 `.md` 判定ヘルパー）を推奨案として `plan.md` へ反映した。
- 残件は人間による未決事項 2 点および `plan.md` の承認である。
