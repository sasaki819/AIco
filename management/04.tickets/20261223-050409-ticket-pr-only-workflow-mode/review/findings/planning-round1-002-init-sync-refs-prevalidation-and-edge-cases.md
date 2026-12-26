---
id: planning-round1-002-init-sync-refs-prevalidation-and-edge-cases
title: init.py の sync_all_bidirectional_refs 事前検証順序と切替エッジケースが未定義
status: done
created: 2026-12-25 00:13:57
updated: 2026-12-25 08:32:16
severity: major
reviewer: worker-high
---

# init.py の sync_all_bidirectional_refs 事前検証順序と切替エッジケースが未定義

## 対象

- `management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（§3 表 `init.py`、§5 `init.py` 切替・補完仕様）
- `template/management/scripts/init.py`（L216-L232、L300-L355、L381-L389）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **事前検証順序の欠落による部分書き込みリスク**：現行 `init.py:322, 335` は `save_manifest()` 前に `pr_template` と `plan_sync()` の事前検証を行い、エラー時の部分更新を防いでいる。`plan.md` §5 には `sync_all_bidirectional_refs()` の競合検査をいつ実行するかの記載がなく、`save_manifest()`・`pr_template` 配置・`apply_sync()` の後に矛盾停止すると `aico-manifest.json` のみ `local-update` へ書き換わった不整合状態が残る。全ファイル書き込み前に `sync_all_bidirectional_refs(..., dry_run=True)` 相当の競合検査を完了させる順序を明記する必要がある。
- **CLI・対話・異常系のエッジケース未定義**：
  - `init.py:216` の `has_setting_args` に `args.sync_refs` を含めないと、TTY 上で `--sync-refs` 単独指定した際に対話ウィザードへ誤遷移する。
  - 対話ウィザード内で `pr-only` → `local-update` へ切り替えた場合も双方向補完を実行するか明記が必要である。
  - 旧マニフェスト（`integration_policy` キー欠損）で `local-update` 維持のまま `init.py` を再実行した際にキーを明示追記するか省略維持するかが未定義である。
  - エラー終了時 JSON `data`（`init.py:381-389`）への `integration_policy`・`synced_ref_files` 収録有無、および `--dry-run` 時の `synced_ref_files` / `changed_files` 収録内容が未定義である。
  - 更新後が `"pr-only"` の場合に `--dry-run` 指定時でも統合ブランチ／detached HEAD を拒否するか、また既存 `aico-manifest.json` の `integration_policy` が不正値だった場合に `init.py --integration-policy local-update` による上書き修復を許可するか否かを明確化する必要がある。

## 採否判断（人間選別）

- **判断**：採用（2026-12-25 人間承認）
- **理由**：`init.py` の部分書き込み防止に向けた事前競合検査順序と、`--sync-refs`・対話切替・旧キー・異常系修復・JSON 出力契約を `plan.md` で確定するため。

## 修正内容

- **修正概要**：`plan.md` §5 を改訂し、`init.py` の fail-closed 実行順序（`save_manifest()` 前に `sync_all_bidirectional_refs(..., dry_run=True)` の競合事前検証を実行）、`has_setting_args` への `--integration-policy`・`--sync-refs` 追加、対話ウィザード内切替時の双方向補完、旧マニフェスト欠損キーの `"local-update"` 明示補完、不正値からの上書き修復許可、`--dry-run` 時のブランチガード適用、および正常・`--dry-run`・エラー終了時すべてでの JSON `data`（`integration_policy`・`synced_ref_files`）契約を明記した。
- **関連コミット**：未コミット（比較基点 `4729985`＋作業ツリー修正）

## 独立再確認結果

- **判定**：解消確認済み（2026-12-25、`worker-high`）
- **照合根拠**：
  - `plan.md` §5 に fail-closed 実行順序（1〜8）が明記され、`save_manifest()` 前に `sync_all_bidirectional_refs(new_ctx, timestamp=ts, dry_run=True)` を実行する順序で部分更新を防止できることを現行 `init.py`（L296-L355）と照合した。
  - `has_setting_args`（現行 `init.py:230-245`）への `args.integration_policy is not None` および `bool(args.sync_refs)` の追加、対話ウィザード内切替時の補完、旧キー欠損時の `"local-update"` 明示補完、不正値からの上書き修復許可、`--dry-run` 時のブランチガード適用、および正常・`--dry-run`・エラー終了時すべてでの JSON `data`（`integration_policy`・`synced_ref_files`）収録が網羅されている。
  - 備考：不正値修復ルートにおける旧 `ctx.manifest["integration_policy"]` 取得の `strict=False` 未定義については、新規指摘（`planning-round2-001`）として分離起票する。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：計画レビュー再確認のため、実装コード・自動テスト実行・Windows 11 検証は未実施。
