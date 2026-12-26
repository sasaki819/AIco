---
id: planning-round1-010-verification-plan-gaps-windows-and-legacy-root
title: 検証方針に pr-only 切替・異常値・衝突・Windows 環境の検証観点が不足
status: done
created: 2026-12-25 00:13:58
updated: 2026-12-25 08:32:16
severity: minor
reviewer: worker-high
---

# 検証方針に pr-only 切替・異常値・衝突・Windows 環境の検証観点が不足

## 対象

- `management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（検証方針、ステップ一覧）
- `tests/test_daily_scripts.py`、`tests/test_lifecycle.py`
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **追加が望ましい主要テスト観点の不足**：計画の検証方針に以下の観点が明記されていない。
  - `pr-only` 導入先での次版アップグレード（`integration_policy: "pr-only"` 保持・非統合ブランチ実行）および非常口 `installer/upgrade.py` 直実行での detached HEAD・統合ブランチ拒否検証。
  - `doctor.py` の `integration_policy` 不正値（非文字列・許容値外・`null`）時の完走と Cat 2 `ERROR` 検証、`pr-only` かつ `merge_group` / `target_branch is None` 時の「一覧 5 ファイル検査＋`review/index.md` のみスキップ」検証。
  - `rebuild_indexes.py --scope reviews --target` の `pr-only` 統合ブランチ拒否検証。
  - `sync_all_bidirectional_refs()` の `archived/` 記録・壊れた参照・自己参照・`parent` と別親 `children` 食い違い矛盾のテスト。
  - `runbook_record` の別 Runbook 間 ID 衝突時の `build_relations_index` / `followup_from` テスト、および `pr-only` で `branch != current_branch` の `done` / `cancelled` チケットに対する `ticket_status.py` 判定テスト。
- **Windows 環境と運営領域検証の境界明記**：Windows 11 通常権限（`gsudo -i Medium`）では開発者モード無効時にシンボリックリンク系テストが skip となる可能性があるため、管理者権限での実検証と区別して記録すべきである。またルート直下の `tools/aico doctor --strict` / `tools\aico.bat doctor --strict` は旧版（v0.5.1）運営領域の健全性確認であり、`template/` 新版の動作確認は `tests/` 側で担保する旨を明記すると検証範囲が明確になる。

## 採否判断（人間選別）

- **判断**：採用（2026-12-25 人間承認）
- **理由**：`plan.md` の検証方針へ異常系・競合・Windows 通常権限 skip・旧運営領域 `doctor` 境界のテスト観点を補完するため。

## 修正内容

- **修正概要**：`plan.md` の検証方針へ、`pr-only` 保持アップグレード・非常口 `installer/upgrade.py` 直実行での detached HEAD / 統合ブランチ拒否・`doctor.py` 不正値継続診断と `merge_group` / `target_branch is None`・`rebuild_indexes.py --scope reviews --target` 拒否・`sync_all_bidirectional_refs()` の `archived/` / 壊れた参照 / 自己参照 / 2 種複数親矛盾 / `init.py` 事前検証・`runbook_record` 別 Runbook 間 ID 衝突・`ticket_status.py` の特定／未特定双方と `branch != current_branch` 判定・Windows 11 通常権限 symlink skip の区別・ルート直下 `tools/aico doctor --strict` が旧版（v0.5.1）確認である境界明記を追加した。
- **関連コミット**：未コミット（比較基点 `4729985`＋作業ツリー修正）

## 独立再確認結果

- **判定**：解消確認済み（2026-12-25、`worker-high`）
- **照合根拠**：
  - `plan.md` 検証方針に、`pr-only` 保持アップグレード・非常口 `installer/upgrade.py` 直実行拒否、`doctor.py` 不正値継続診断と `merge_group` / `target_branch is None`、`rebuild_indexes.py --scope reviews --target` 拒否、`sync_all_bidirectional_refs()` の `archived/`・壊れた参照・自己参照・2 種複数親矛盾、`runbook_record` 別 Runbook 間 ID 衝突と `followup_from`、`ticket_status.py` の特定／未特定双方と `branch != current_branch` 判定がすべて追加されている。
  - Windows 11 通常権限（`gsudo -i Medium`）での symlink skip と管理者権限検証の区別、およびルート直下 `tools/aico doctor --strict` / `tools\aico.bat doctor --strict` が旧版（v0.5.1）運営領域確認であり `template/` 新版は `tests/` で担保する境界が明記されている。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：計画レビュー再確認のため、実装コード・自動テスト実行・Windows 11 検証は未実施。
