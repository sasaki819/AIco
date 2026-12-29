---
id: implementation-round1-010-claude-md-bom-fix-missing-outside-doctor
title: CLAUDE.md の BOM で止まったとき、sync_agents.py と upgrade.py が直し方を示さず、更新が途中で残る
status: in-progress
created: 2026-12-29 20:52:22
updated: 2026-12-29 22:22:30
severity: minor
reviewer: worker-high
---

# CLAUDE.md の BOM で止まったとき、sync_agents.py と upgrade.py が直し方を示さず、更新が途中で残る

## 対象

- `template/management/scripts/_lib/agents_sync.py`：1003〜1024 行（`plan_sync()` の `CLAUDE.md` の処理）
- `installer/upgrade.py`：1329〜1335 行（書き込む前の `AGENTS.md` の検査）、1481〜1482 行（ステップ 4 の失敗の表示）
- `tests/test_daily_scripts.py`：5268 行
- 比較基点：`ecf430d`

## 指摘内容と根拠

`CLAUDE.md` に BOM が付いている場合の直し方を示すのは、`doctor.py` だけである。  
`sync_agents.py`・`init.py`・`upgrade.py` は原因だけを示す。`upgrade.py` は、ファイルを書き換えた後に止まる。

### 再現

- `sync_agents.py` と `init.py --tools claude` は、`CLAUDE.md: UTF-8 BOM が含まれています` とだけ表示して停止した。変更前は、理由は誤っていたが、「独自内容を AGENTS.md のマーカー外へ退避してから再実行してください」という行動の案内があった。
- 変更前の版を導入したリポジトリの `CLAUDE.md` に BOM を付けてコミットし、変更後の `upgrade.py` を実行した。次の表示で、ステップ 4 で失敗した。

  ```text
  ステップ4 (sync_agents.py) に失敗しました: {"status":"error",...,"errors":["CLAUDE.md: UTF-8 BOM が含まれています"],"data":{}}
  ```

  このとき、配布元の内容への置き換えは終わっており、26 件の変更が作業ツリーに残った。もう一度実行すると、「未コミット変更があるためアップデートを中止します」と表示された。

`doctor.py` の案内（必要な記述を移し、`CLAUDE.md` を削除してから `sync_agents` を実行する）のとおりにすると、直ることは確かめた。

### 影響と根拠

- 不具合 18 の表は、場所に `sync_agents.py` と `installer/upgrade.py` を挙げている。`plan.md` 2.7 節も、`CLAUDE.md` は「BOM を原因として示し、（中略）作り直すことを案内する」とする。
- 書き換えた後に止まることは、変更前から同じである。ただし、同じ不具合 18 で直した `AGENTS.md` と退避原本は書き込む前に止まり、不具合 6 では、更新が途中で残ることを不具合として直した。`CLAUDE.md` だけ扱いが違う。
- `test_bom_is_named_only_where_it_matters_and_is_repaired_as_guided` は、案内のない文言を期待値にしている。
- BOM があれば、変更前の `doctor.py` でも `ERROR` になっていた。失われるものもないため、`minor` とした。

### 直す案

- **案 1（推奨）**：`sync_agents.py` のエラーに、`doctor.py` と同じ直し方を添える。`upgrade.py` は、claude を使う設定で `CLAUDE.md` が置き換えられない状態（BOM・UTF-8 でない・独自の記述がある）なら、書き込む前に、直し方を示して停止する。弱点は、`upgrade.py` が `_lib/` を読み込めないため、判定を重ねて持つことである。
- **案 2**：`sync_agents.py` のエラーに直し方を添えるだけにする。`upgrade.py` の表示にも含まれるため小さく直せるが、更新が途中で残ることは変わらない。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 不具合 18 で直した `AGENTS.md` と扱いが違い、更新が途中で残るため、直す。
  - 案 1 を採る。`sync_agents.py` のエラーに直し方を添え、`upgrade.py` は書き込む前に停止する。判定を 2 か所で持つことは受け入れる。

## 修正内容

- **修正概要**：
  - `sync_agents.py` と `init.py` は、`CLAUDE.md` に BOM があるか、UTF-8 でない場合に、`doctor.py` と同じ直し方を添えて停止する（`_lib/agents_sync.py` の `plan_sync()`）。
  - `upgrade.py` は、claude を使う設定で `CLAUDE.md` を置き換えられない場合（BOM がある・UTF-8 でない・独自の記述がある）に、書き込む前に、直し方を示して停止する。`--dry-run` でも同じとする。
  - 仕様書（`07.scripts.md` 4.4 節、`08.adoption-and-migration.md`）も揃えた。
- **確認**：3 通りの原因のそれぞれで、どのファイルも変えずに停止することと、案内どおりにすると更新できることを確かめる自動テストを加えた。claude を使わない設定では停止しない。わざと壊した写しで、テストが失敗することも確かめた。
- **関連コミット**：`fa66866`

## 独立再確認結果

<!-- 独立コンテキストでの再確認結果、実行環境、未確認事項を記録する -->
