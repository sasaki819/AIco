---
id: implementation-round3-003-doctor-checks-other-skill-md-than-sync
title: スキルの本文ではない SKILL.md について、doctor.py が確かめる範囲が、同期の処理と違う
status: done
created: 2026-12-30 00:36:05
updated: 2026-12-30 14:31:33
severity: minor
reviewer: worker-high
---

# スキルの本文ではない SKILL.md について、doctor.py が確かめる範囲が、同期の処理と違う

## 対象

- `template/management/scripts/doctor.py`：767〜782 行（スキルの検査）
- `template/management/scripts/_lib/agents_sync.py`：665〜677 行（同期の処理が、読み込めない `SKILL.md` を記録する範囲）
- `docs/03.spec/07.scripts.md`：526 行
- 比較基点：`2ff4a9f`

## 指摘内容と根拠

同期の処理は、`.agents/skills/` 以下にあるすべての `SKILL.md` を対象にする（シンボリックリンクの先を除く）。  
一方、`doctor.py` が確かめるのは、スキルのフォルダの中だけで、シンボリックリンクのフォルダの中も見る。  
このため、次の 2 つの場合に、診断の結果が、同期の状態と合わない。

2 回目の再確認の担当者（007〜011）が、1 つ目の場合を、今回の差分より前からある問題として報告した。  
このチケットの変更が原因のため、後続チケットへは回さず、指摘として登録した。2 つ目の場合は、直し方を試すときに確かめた。

### 再現

UTF-8 の内容で同期した後に、UTF-8 でない内容に変えた。

| 置き方 | `sync_agents.py --check` | `3d94173` の `doctor.py` | 変更前（`ecf430d`）の `doctor.py` |
| :--- | :--- | :--- | :--- |
| `.agents/skills/SKILL.md`（スキルのフォルダに入れていない） | `1`（「同期できません」） | `0`。正常と表示し、このファイルに触れない | `1`（同期のドリフト） |
| スキルのフォルダがシンボリックリンクで、その下位のフォルダにある `SKILL.md` | `0`（同期の対象ではない） | `1`。このファイルを `ERROR` にする | `0` |

### 影響と根拠

- 1 つ目は、`implementation-round2-009` と同じ原因の、残りの場合である。このチケットの最初の実装（`2dd5463`）で、読み込めない `SKILL.md` の写しを、消さずに残すようにしてから起きる（前後の版で実行して確かめた）。
- 2 つ目は、`implementation-round2-009` の修正（`fe0608b`）で起きるようになった。
- どちらも、置き方がまれで、ファイルが失われることもないため、`minor` とした。

### 直す案

- **案 1（推奨）**：`doctor.py` が確かめる範囲を、同期の処理と同じにする。`.agents/skills/` 以下の `SKILL.md` のうち、スキルの本文ではないものを、まとめて確かめる。写しで試し、上の 2 つの場合と、1 段下・2 段下のフォルダにある場合のすべてで、`sync_agents.py --check` の結果と一致することを確かめた。行数は増えない。
- **案 2**：見送る。起きることはまれだが、1 つ目の場合は、同期できていないのに正常と表示し続ける。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-30、人間が承認）
- **理由・方針**：
  - 同期できていない `SKILL.md` があるのに正常と表示する場合が、`implementation-round2-009` の修正の後も残っているため、直す。
  - 案 1 を採る。`doctor.py` が確かめる範囲を、同期の処理と同じにする。

## 修正内容

- **修正概要**：
  - 同期の対象にするファイルの範囲を、`_lib/agents_sync.py` の `iter_skill_files()` で決め、同期の処理と `doctor.py` の両方で使うようにした。
  - `doctor.py` は、この範囲にあって、スキルの本文ではない `SKILL.md` が UTF-8 でない場合に、`ERROR` にする。
  - 仕様書（`07.scripts.md` 5.3 節）に、対象と範囲を書いた。
- **試した案との違い**：`doctor.py` に条件を書くだけの形では、シンボリックリンクのファイルと `__pycache__` の扱いで食い違いが残る。このため、範囲を 1 か所で決める形にした。スクリプトは 11 行増えた。
- **確認**：
  - 指摘の 2 つの置き方に、1 段下・2 段下のフォルダ、シンボリックリンクのファイル、`__pycache__` の中を加えた 6 つで、`sync_agents.py --check` と `doctor.py` の結果が一致した。修正前は、4 つで食い違った。
  - 同期の結果（出力と作られるファイル）は、処理を整理する前と同じだった。使うツールの 3 通りと、スキルの置き方の 5 通りを組み合わせて比べた。
  - 範囲の決め方を 7 通りに壊すと、すべてテストが検出した。
- **関連コミット**：`81c9501`

## 独立再確認結果

- **判定**：解消（`done`・比較基点 `0e79007`・対象 `a7cacf2`／修正 `81c9501`）
- **確認内容**：
  - `template/management/scripts/_lib/agents_sync.py`（647〜655・677 行）の `iter_skill_files()` を `_plan_skills_and_overlays()` と `doctor.py`（27・769〜777 行）で共有しており、`iter_skill_files()` の抽出条件が変更前の同期処理と同一であることを実物で確認した。
  - `docs/03.spec/07.scripts.md` 5.3 節（526 行）の「スキルの本文ではない `SKILL.md`」「確かめる範囲は同期の対象と同じで、シンボリックリンクと、その先にあるものは含まない」という記述と実装が一致していることを確認した。
  - `/tmp` 配下の独立コピー（`init.py --tools claude` で初期化、UTF-8 で同期後に CP932 化）で、6 パターンすべてについて `sync_agents.py --check` と `doctor.py` の終了コード・`スキル・ワーカー同期` の判定・`OK4` 表示が一致することを確認した（加えて `.agents/skills/SKILL.md` がシンボリックリンクファイルの場合も `0`/`0`/`OK4` で一致）。
    - `.agents/skills/SKILL.md`：sync `1` / doctor `1`（`OK4` なし。`0e79007` では doctor が報告しなかった）。
    - `.agents/skills/own-skill/sub/SKILL.md`：sync `1` / doctor `1`（`OK4` なし）。
    - `.agents/skills/own-skill/sub/deep/SKILL.md`：sync `1` / doctor `1`（`OK4` なし）。
    - `.agents/skills/linked-skill/sub/SKILL.md`（シンボリックリンクのフォルダ配下）：sync `0` / doctor `0`（`OK4` あり。`0e79007` では doctor が `ERROR`）。
    - `.agents/skills/own-skill/sub/SKILL.md`（シンボリックリンクのファイル）：sync `0` / doctor `0`（`OK4` あり。`0e79007` では doctor が `ERROR`）。
    - `.agents/skills/own-skill/__pycache__/SKILL.md`：sync `0` / doctor `0`（`OK4` あり。`0e79007` では doctor が `ERROR`）。
  - 破壊テスト（`/tmp` 写し）で、`doctor.py` から直下 `SKILL.md` を除外する壊し方と、`iter_skill_files()` でシンボリックリンクを含める壊し方の双方を `tests.test_daily_scripts.TestDoctorUnreadableFiles` が検出した。
  - `python3 -m unittest tests.test_daily_scripts tests.test_lib -v` で 181 件中 180 件通過（失敗 1 件はシェルの `GIT_EDITOR=false` 起因の別テストで、`env -u GIT_EDITOR` で通過を確認）。
- **付記（今回の差分外）**：
  - `.agents/skills/__pycache__/SKILL.md`（`.agents/skills/` 直下の `__pycache__` 内）は、`doctor.py` 779 行目の既存ループ（`skills_root.iterdir()`）がスキルの本文として扱うため、sync `0` / doctor `1` と食い違う（`0e79007` から同じ既知挙動で、今回の差分による後退ではない）。
  - `aico-archive` 有効・無効時の `.agents/skills/aico-archive/sub/SKILL.md` も `0e79007` と同一挙動（双方終了コード `1`）。
- **実行環境**：Linux 7.0.0-56-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0
- **未確認事項**：Windows 11 での動作、修正内容に記載されたツール 3 通り × スキル配置 5 通りの全網羅比較、他テストファイル（`test_lifecycle`・`test_installer` 等）。
