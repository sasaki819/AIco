---
id: planning-round1-001-upgrade-detached-head-and-standalone-validation
title: installer/install.py と upgrade.py の standalone 制約および detached HEAD 判定欠陥が未計画
status: done
created: 2026-12-25 00:13:57
updated: 2026-12-25 08:32:16
severity: major
reviewer: worker-high
---

# installer/install.py と upgrade.py の standalone 制約および detached HEAD 判定欠陥が未計画

## 対象

- `management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（§2「マニフェスト設定（`integration_policy`）と後方互換」、§3「ブランチガード仕様」）
- `installer/install.py`（L647-L661）
- `installer/upgrade.py`（L1303-L1328、L1487-L1515）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **detached HEAD 判定の欠陥（`installer/upgrade.py:1322-1328`）**：現行のブランチガードは `git rev-parse --abbrev-ref HEAD` を使用しており、detached HEAD 時には非空文字列 `"HEAD"` を返す。`pr-only` 時に `current_branch != integ` だけで判定すると、detached HEAD が非統合ブランチとして素通りしてアップグレードが誤実行される。`_lib/git_utils.py:61` と同様に `git symbolic-ref --quiet --short HEAD` を用いて detached HEAD および非 Git 状態を `None`（拒否対象）として判定する変更仕様を `plan.md` に明記する必要がある。
- **standalone（stdlib-only）制約下の重複検証ロジック未記載**：`installer/install.py` および `installer/upgrade.py` は単体実行前提で `_lib/manifest.py`・`_lib/validation.py` を import できない。許容値（`"local-update"` / `"pr-only"`）および型検証（非文字列・`null`・未知値の fail-closed 拒否）を各スクリプト内に独立実装する旨を明記する必要がある。
- **検証順序および配布元検証の抜け漏れ**：`installer/upgrade.py` では `cur_manifest["integration_policy"]` を Step 1・ブランチガードより前（現行 `optional_skills` 検証直後 `upgrade.py:1303-1312`）に検証する順序と、配布元 `tpl_manifest["integration_policy"]` の事前検証（`plan.md` §2 は `install.py` 側のみ記載）が未記載である。また `cur_manifest` への欠損補完時、キー配置順（末尾追加で許容するか）も揃えておくとよい。

## 採否判断（人間選別）

- **判断**：採用（2026-12-25 人間承認）
- **理由**：`installer/upgrade.py` の detached HEAD 素通り欠陥防止、standalone 検証および検証順序の明確化を `plan.md` へ反映するため。

## 修正内容

- **修正概要**：`plan.md` §2 および §3 を改訂し、`installer/install.py`・`installer/upgrade.py` が standalone（stdlib-only）制約下で `_lib/` を import せず独立検証ヘルパーを実装する旨、配布元・導入先双方の `integration_policy` 事前検証順序（`optional_skills` 検証直後・ブランチガード前）、Step 4 の `integration_branch` 直後へのキー欠損補完、および `installer/upgrade.py` のブランチガードを `git rev-parse --abbrev-ref HEAD` から `git symbolic-ref --quiet --short HEAD` へ置換して detached HEAD・非 Git 状態を `None`（拒否対象）とする仕様を明記した。
- **関連コミット**：未コミット（比較基点 `4729985`＋作業ツリー修正）

## 独立再確認結果

- **判定**：解消確認済み（2026-12-25、`worker-high`）
- **照合根拠**：
  - `plan.md` §2 に、`installer/install.py`・`installer/upgrade.py` が `_lib/` を import しない standalone（stdlib-only）制約下で定数と独立検証ヘルパーを実装する旨が明記されている。
  - `installer/upgrade.py`（L1126-L1136）の `optional_skills` 検証直後（Step 1・ブランチガード前）に、導入先 `cur_manifest` と配布元 `tpl_manifest` 双方の `integration_policy` を fail-closed 検証する順序、および Step 4 での `integration_branch` 直後へのキー欠損補完（JSON キー順維持）が明記されている。
  - `installer/upgrade.py`（L1138-L1144）の `git rev-parse --abbrev-ref HEAD` を `_lib/git_utils.py:61` と同じ `git symbolic-ref --quiet --short HEAD` へ置換し、detached HEAD・非 Git 状態を `None`（拒否対象）とする仕様が §2・§3 に反映されている。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：計画レビュー再確認のため、実装コード・自動テスト実行・Windows 11 検証は未実施。
