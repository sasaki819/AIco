---
id: implementation-round1-001-upgrade-non-string-integration-branch-guard
title: installer/upgrade.py が integration_branch の非文字列値を拒否せず pr-only のブランチガードを通過する
status: done
created: 2026-12-26 12:53:27
updated: 2026-12-27 00:07:59
severity: minor
reviewer: worker-high
---

# installer/upgrade.py が integration_branch の非文字列値を拒否せず pr-only のブランチガードを通過する

## 対象

- `installer/upgrade.py`（L452〜L471 `_require_upgrade_branch()`、L1188〜L1189 呼び出し側）
- 対比：`template/management/scripts/_lib/validation.py`（L169〜L182 `_require_non_integration_branch()`）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **問題**：`installer/upgrade.py` L1188 は `str(cur_manifest.get("integration_branch", "")).strip()` で値を文字列化してからガードへ渡す。  
  `null` は文字列 `"None"` になるため、L454 の空判定にも L460 の統合ブランチ一致判定にも該当しない。  
  その結果、`pr-only` では統合ブランチ上でもガードを通過する。
- **`_lib` 側との食い違い**：`_require_non_integration_branch()` は文字列以外を空扱いにして `integration_branch が不正なためブランチを判定できません` で拒否する。
- **仕様との差**：`docs/03.spec/08.adoption-and-migration.md` L237 は、`pr-only` での統合ブランチ上の実行を終了コード `1` で拒否すると定めている。
- **再現した事実**（模擬リポジトリ、Linux）：
  1. `setup_installed_repo` で導入し、`aico-manifest.json` を `"integration_policy": "pr-only"`・`"integration_branch": null` に変更して `develop` 上でコミットする。
  2. `develop` 上で配布元の `installer/upgrade.py --source <配布元> --json` を直接実行する。
  3. ガードを通過して資材を書き換えた後、「ステップ4 (sync_agents.py) に失敗しました」で終了コード `1` となる。`management/scripts/` と `aico-manifest.json` の変更が作業ツリーに残る。
  - 値が `5`・`["develop"]` の場合も同じ結果となった。空文字 `""` は書き込み前に正しく拒否された。
- **影響範囲**：マニフェストが壊れている場合に限られる。  
  `update.py` 経由では `_lib` 側のガードが書き込み前に拒否することを確認した。`local-update` でも `"None"` が現在ブランチと一致しないため拒否される。  
  コミットは行われず Git で戻せるため、重要度は `minor` とした。
- **改善案**：`integration_branch` が文字列でない場合は空文字として扱い、既存の「未設定」エラーで書き込み前に停止する。`pr-only` かつ `null` のテストも追加する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-26）
- **理由**：`pr-only` で統合ブランチ上の実行を拒否できない入力があり、`_lib` 側の判定とも食い違うため、`integration_branch` が文字列以外の場合も書き込み前に停止するよう修正する。

## 修正内容

- **修正概要**：`installer/upgrade.py` の `_require_upgrade_branch()` が、`integration_branch` の値を文字列化せずに受け取り、文字列以外と空文字を「未設定または不正」として書き込み前に `UpgradeError`（終了コード `1`）で停止するよう変更した。`local-update`・`pr-only` の両方に適用される。
- **仕様書**：`docs/03.spec/08.adoption-and-migration.md` 5.1 節と `docs/03.spec/07.scripts.md`「ブランチ更新責務ガード」に、この扱いを明記した。
- **テスト**：`tests/test_lifecycle.py` に `test_upgrade_rejects_unusable_integration_branch` を追加した。  
  空文字・空白のみ・`null`・数値・配列を両ポリシーで試し、終了コード `1` とファイルの無変更を確かめる。
- **検証**：Linux（Python 3.14.4）と Windows 11（管理者権限・通常権限、Python 3.15.2）で自動テスト 157 件が失敗 0 件、`doctor --strict` も通過した。  
  Windows 11 通常権限のみ、シンボリックリンク作成権限の不足で既存テストに skip が 24 件ある。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-pr-only-workflow-mode` 上、比較基点 `4729985` からの差分）

## 独立再確認結果

- **判定**：解消（`done`）
- **照合内容**：
  - **再現手順**：模擬リポジトリで `installer/upgrade.py --source <配布元> --json` を直接実行した。  
    `pr-only`・`local-update` の両方で、`integration_branch` が `null`・`5`・`["develop"]`・空文字・空白のみの場合は、通常実行・`--dry-run` とも終了コード `1` でファイルは無変更だった。
  - **正常値**：`"develop"` では、`pr-only` は作業ブランチのみ、`local-update` は統合ブランチのみ通過し、detached HEAD は拒否した。  
    前後に空白や改行がある値も、ガードの判定は同じだった。  
    文字列値の扱いは修正前の `str(値).strip()` と等価である。
  - **参考（指摘対象外）**：前後に空白がある値は、ガード通過後の `rebuild_indexes.py` または `doctor.py` が終了コード `1` とする。  
    `local-update` の失敗は比較基点 `4729985` でも再現したため、今回の修正によるものではない。
  - **`update.py` 経由**：`null`・`5` は両ポリシーとも書き込み前に拒否した。
  - **仕様書との一致**：`docs/03.spec/08.adoption-and-migration.md` 5.1 節・5.4 節の記述は実装と一致する。
  - **テストの検出力**：複製で判定を修正前へ戻すと `test_upgrade_rejects_unusable_integration_branch` が失敗した。  
    空判定だけを無効にした場合も同じく失敗した。
  - **自動テスト**：Python 3.14.4・3.11.18 の両方で 157 件が失敗 0 件、skip 0 件だった。
- **実行環境**：Ubuntu 26.04.1 LTS（Linux 7.0.0-48-generic x86_64） / Python 3.14.4・3.11.18 / uv 0.13.8
- **未確認事項**：Windows 11 での実行は再確認していない。
