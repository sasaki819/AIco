---
id: implementation-round1-003-test-gaps-guards-and-malformed-refs
title: local-update の統合ブランチガードと不正形式の参照を守る自動テストが不足している
status: done
created: 2026-12-26 12:53:27
updated: 2026-12-27 00:08:00
severity: minor
reviewer: worker-high
---

# local-update の統合ブランチガードと不正形式の参照を守る自動テストが不足している

## 対象

- `tests/test_daily_scripts.py`（L3353〜 `test_local_update_branch_guard_is_unchanged`）
- `tests/test_lib.py`（L2137〜 `test_sync_all_fails_closed_and_lists_every_error`）
- 対比：`docs/03.spec/07.scripts.md`（L126〜 ブランチ更新責務ガード、L505 必須検証項目「衝突・原子的更新・ガード」）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **確認方法**：複製したリポジトリで実装を 1 か所ずつ壊し、自動テストが失敗するかを確かめた。48 種類のうち 41 種類は検出され、次の 7 種類は検出されなかった（複製環境では Git 管理情報がなく必ず失敗する既存の 1 件を除き、全テストが成功した）。
- **`local-update` の統合ブランチガード（4 種類）**：`create_ticket.py`・`create_adr.py`・`create_runbook_record.py`・`archive_record.py` のガードを常に解除しても検出されない。  
  `test_local_update_branch_guard_is_unchanged` が拒否を確かめるのは `create_discussion.py`・`create_runbook.py`・`rebuild_indexes.py` の 3 本だけである。  
  `07.scripts.md` は 7 本すべてを対象とし、L505 で拒否と解除の検証を必須としている。`create_ticket.py` は今回ガードの戻り値を使うよう変更されており、AC 1 の後方互換を守る意味でも確認が必要である。
- **`integration_branch` が不正な場合のガード（2 種類）**：`_lib/validation.py` L173 と `installer/upgrade.py` L454 の空判定を無効にしても検出されない。`implementation-round1-001` の見落としにもつながっている。
- **参照キーの型が不正な場合の停止（1 種類）**：`_lib/references.py` L176〜L177 の検査を無効にしても検出されない。  
  無効にした状態で `tickets: some-text` を持つ議事録に `init.py --sync-refs` を実行すると、元の値が補完結果で上書きされて失われた。現在の実装では正しく停止する。
- **影響範囲**：現在の実装はいずれも正しく動作しており、将来の変更で壊れたときに気づけないという問題である。このため重要度は `minor` とした。
- **改善案**：
  - `test_local_update_branch_guard_is_unchanged` の対象を 7 本へ広げる。
  - `integration_branch` が空・`null` の場合の拒否を、`_lib` 側と `installer/upgrade.py` 側の双方で確かめる。
  - 参照キーの型が不正な場合に、書き込みなしで停止することを確かめる。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-26）
- **理由**：将来の変更で壊れたときに自動テストで検出できるようにするため、不足している 7 か所のテストを追加する。

## 修正内容

- **修正概要**：
  - `test_local_update_branch_guard_is_unchanged` の対象を、`docs/03.spec/07.scripts.md`「ブランチ更新責務ガード」で `local-update` 時に統合ブランチ必須とする 7 スクリプトすべてへ広げた。
  - `test_guards_by_policy_and_head_state` に、`integration_branch` が不正な場合の拒否を追加した。`installer/upgrade.py` 側は `implementation-round1-001` のテストで確かめる。
  - `test_sync_all_fails_closed_and_lists_every_error` に、参照キーの型が不正な 2 種類（配列キーの文字列、単一値キーの配列）を追加した。
- **仕様書**：`docs/03.spec/07.scripts.md` 6.2 節の検証項目に、上記の観点を明記した。
- **検出力の確認**：指摘された 7 か所を含む 13 通りに実装を壊し、すべてでテストが失敗することを確かめた。
- **検証**：Linux（Python 3.14.4）と Windows 11（管理者権限・通常権限、Python 3.15.2）で自動テスト 157 件が失敗 0 件、`doctor --strict` も通過した。  
  Windows 11 通常権限のみ、シンボリックリンク作成権限の不足で既存テストに skip が 24 件ある。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-pr-only-workflow-mode` 上、比較基点 `4729985` からの差分）

## 独立再確認結果

- **判定**：解消（`done`）
- **照合内容**：
  - **再現手順**：複製したリポジトリで実装を 1 か所ずつ壊し、対象テストを実行した。  
    指摘で検出されなかった 7 種類を含む 12 通りすべてでアサーションが失敗し、未変更の複製では成功した。
  - **`local-update` のガード**：7 スクリプトそれぞれの解除を `test_local_update_branch_guard_is_unchanged` が検出した。  
    `require_integration_branch()` の呼び出し元は、この 7 本と `update.py`（解除不可の別区分）である。
  - **`integration_branch` の不正値**：`_lib/validation.py` の空判定の無効化は `test_guards_by_policy_and_head_state` が検出した。  
    `installer/upgrade.py` 側は `test_upgrade_rejects_unusable_integration_branch` が検出した。
  - **参照キーの型不正**：検査の無効化、配列キーのみの見逃し、単一値キーのみの見逃しを `test_sync_all_fails_closed_and_lists_every_error` が検出した。
  - **仕様書との一致**：`docs/03.spec/07.scripts.md` 6.2 節の検証項目は、追加したテストと一致する。
  - **自動テスト**：Python 3.14.4・3.11.18 の両方で 157 件が失敗 0 件、skip 0 件だった。
- **実行環境**：Ubuntu 26.04.1 LTS（Linux 7.0.0-48-generic x86_64） / Python 3.14.4・3.11.18 / uv 0.13.8
- **未確認事項**：Windows 11 での実行は再確認していない。
