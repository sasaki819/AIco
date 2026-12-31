---
id: planning-round1-001-sync-doctor-interface-and-category-routing
title: sync_agents.py・init.py・doctor.py 間の契約と Category 3・4・5 分担が未定義
status: done
created: 2026-12-31 19:43:37
updated: 2026-12-31 19:54:22
severity: major
reviewer: worker-high
---

# sync_agents.py・init.py・doctor.py 間の契約と Category 3・4・5 分担が未定義

## 対象

- 比較基点：`main`（`6151667`）
- [plan.md](../../plan.md) §2・§3（L15-37）
- [001-impact-analysis.md](../../notes/001-impact-analysis.md) §2・§3（L28-44）
- 照合対象：`template/management/scripts/_lib/agents_sync.py`（L40-49, L326-329, L1077-1102, L1168-1242）・`sync_agents.py`（L42-90）・`init.py`（L355, L368-370）・`doctor.py`（L412-422, L622-647, L853-868, L955-961）・`docs/03.spec/07.scripts.md`（L361, L501-503, L522）

## 指摘内容と根拠

`SyncPlan.claude_md_errors` 分離後におけるモジュール間インターフェース契約と、`doctor.py` Category 3・4・5 の具体的な判定・責務分担が未定義のままであり、実装時に仕様ブレや重複エラー・誤分類が発生するおそれがある。

| 論点 | 現状と根拠 | 推奨修正 |
| :--- | :--- | :--- |
| **`SyncPlan` と返却値契約** | ・`plan.md` §2 は手書き `@AGENTS.md` 検出時に `sync_agents.py` が `status="ok"` のままテキスト出力と `data` でスキップ案内を返すとしている<br>・現行 `SyncPlan`（`_lib/agents_sync.py:40-49`）には案内保持フィールドがなく、`apply_sync()`（L1168-1215）・`check_sync_drift()`（L1227-1230）・`diagnose_sync()`（L1233-1241）は `(..., warnings)` や `(drifts, errors, warnings)` のみ返す<br>・`sync_agents.py` の JSON `data`（L82-89、`docs/03.spec/07.scripts.md:361`）への追加キー名、`--check` 時および `init.py`（L355, L368-370）での案内出力有無が未定義である | `SyncPlan` の追加フィールド（例：`notices` 等）、`apply_sync()` / `check_sync_drift()` / `diagnose_sync()` の戻り値契約または `plan_sync()` 直接参照方式、`sync_agents.py`（通常・`--check`）と `init.py` の `data` スキーマを確定して `plan.md` と `07.scripts.md:361` に明記する |
| **`preserve_eol` 適用判定** | ・`apply_sync()` の書き込みループ（`_lib/agents_sync.py:1204-1211`）は `plan.writes` の `(path, content)` を一律 `write_text_atomic(path, content, dry_run=dry_run)` で書き込む<br>・`CLAUDE.md` のみ `preserve_eol=True` にするための保持手段（`SyncPlan.writes` の型拡張か `path == ctx.repo_root / "CLAUDE.md"` 判定か）が未定義である | `apply_sync()` 側での判定方法を `plan.md` に明記する（互換性を保つなら `path == ctx.repo_root / "CLAUDE.md"` 判定または別フィールドで管理する） |
| **Category 3 の種別異常判定** | ・現行 `doctor.py` Category 3（L622-647）は `if not claude_md.is_file():` からの分岐のみのため、破損 symlink・ディレクトリを「存在しません」と誤報告し、通常ファイルへの有効 symlink を通過させる | `claude_md.is_symlink()` と `exists() and not is_file()` を `is_file()` より先に判定する仕様を明記する |
| **Category 4 との重複回避と `claude` 無効時** | ・`plan_sync()` で `CLAUDE.md` が異常（`claude_md_errors`）な場合に `plan.writes` へ積まない保証と、Category 5 で `CLAUDE.md` のマーカー破損を検査する対象（`claude` 有効時のみか無効時も含むか）が未定義である（現行 Category 5 は `CLAUDE.md` を未検査）<br>・`claude` 無効時の非 UTF-8・BOM・symlink／dir 保護 `WARN` が Category 4 の `sync_warns` 経由になる前提と `_sync_warn_remediation`（`doctor.py:420`）の整合、`07.scripts.md:522`（`| CLAUDE.md | 3・4 |`）への Category 5 追記も抜けている | Category 3・4・5 ごとの `claude` 有効／無効×状態マトリクスを `plan.md` に追加し、1 原因 1 カテゴリ（Cat 3：未存在・種別・非 UTF-8・BOM、Cat 4：同期ドリフトおよび無効時保護 `WARN`、Cat 5：有効／無効共通のマーカー破損）と `_sync_warn_remediation`・`07.scripts.md:522` の更新内容を確定する |

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-31）
- **理由**：`SyncPlan`・`sync_agents.py`・`init.py` の `notices` 契約、`preserve_eol` 判定、および `doctor.py` Category 3・4・5 の重複なし分担を計画段階で確定するため。

## 修正内容

- **反映先**：[plan.md](../../plan.md) §2・§3・ステップ 4 および [001-impact-analysis.md](../../notes/001-impact-analysis.md) §3・§4（作業ブランチ未コミット、再確認後にコミット予定）。
- **`SyncPlan`・戻り値・`notices` 契約**：`SyncPlan` へ `notices: list[str]` と `claude_md_errors: list[str]` を追加し、`apply_sync()`・`check_sync_drift()`・`diagnose_sync()` の戻り値タプル後方互換を維持したうえで、`sync_agents.py`（通常・`--check` とも `plan_sync` 参照）および `init.py` の JSON `data["notices"]`・テキスト出力契約を確定した。
- **`preserve_eol` 判定**：`apply_sync()` 書込ループで `path == ctx.repo_root / "CLAUDE.md"` 判定により `CLAUDE.md` のみ `preserve_eol=True` を適用する契約を明記した。
- **Category 3・4・5 分担**：`doctor.py` Category 3 における `is_symlink()` と `exists() and not is_file()` の先行判定、`plan.claude_md_errors` 分離と `plan.writes` / `plan.deletes` 非積載・`diagnose_sync()` の未存在 write 除外・Category 5 読込成功時限定検査、全状態マトリクス、`_sync_warn_remediation` 更新、および `docs/03.spec/07.scripts.md:522` 更新を明記した。

## 独立再確認結果

- **判定**：解消（`done`・2026-12-31）
- **照合結果**：
  - [plan.md](../../plan.md) §2 に `SyncPlan.notices`・`SyncPlan.claude_md_errors` の追加、既存関数（`apply_sync()`・`check_sync_drift()`・`diagnose_sync()`）の戻り値タプル後方互換維持、`plan_sync()` の `collect_errors=False` 時に `errors`・`skill_md_errors`・`claude_md_errors` 非空で `AicoError` 送出（実物 `_lib/agents_sync.py:1106` と整合）が明記されている。
  - `sync_agents.py`（通常・`--dry-run` は既存 `plan`、`--check` は `plan_sync(..., collect_errors=False)` と `_plan_to_drifts()` を参照）および `init.py`（既存 `sync_plan` を参照、`L392`）の JSON `data["notices"]`（常に `list[str]`、空時 `[]`）・テキスト出力・`status` 規則、および `apply_sync()` 書込ループ（`L1205-1212`）の `path == ctx.repo_root / "CLAUDE.md"` 判定が確定している。
  - `plan.md` §3 に `doctor.py` Category 3（`L622-646`）での `is_symlink()` と `exists() and not is_file()` の先行判定、`plan.claude_md_errors` 分離と `plan.writes` / `plan.deletes` 非積載、`diagnose_sync()` の未存在 write ドリフト除外、Category 5 での読込成功時限定 `validate_markers()` 実行、全状態マトリクス、`_sync_warn_remediation`（`doctor.py:419-421`）更新、および `docs/03.spec/07.scripts.md:361, 522`（読込不可表 `3` 単独化）更新が矛盾なく定義されている。
  - 補足（実装時整理で可）：`doctor.py:412-415` の `_sync_error_remediation` の旧 `CLAUDE.md` 分岐および `doctor.py:86` の `_CLAUDE_MD_REMEDIATION` は `plan.md` §3 の旧案内刷新に含めて整理する。
- **実行環境**：Linux `7.0.0-56-generic` (`x86_64`) / Python `3.14.4` / uv `0.13.8` (`x86_64-unknown-linux-gnu`) / 比較基点 `main` (`6151667`)
- **未確認事項**：未実装段階のためコード動作検証・自動テスト全件実行・Windows 11 環境検証・Claude Code 実機検証（AC 2）の再実行は未実施である。
