---
id: implementation-round2-009-doctor-ok-with-unreadable-nested-skill-md
title: スキルの下位のフォルダにある SKILL.md を読み込めないと、同期できていないのに doctor.py が正常と表示する
status: in-progress
created: 2026-12-29 23:17:40
updated: 2026-12-29 23:50:28
severity: minor
reviewer: worker-high
---

# スキルの下位のフォルダにある SKILL.md を読み込めないと、同期できていないのに doctor.py が正常と表示する

## 対象

- `template/management/scripts/_lib/agents_sync.py`：674〜677 行（読み込めない `SKILL.md` の記録）、1167〜1175 行（`diagnose_sync()`）
- `template/management/scripts/doctor.py`：766〜786 行・820〜821 行（スキル・ワーカー同期）
- `docs/03.spec/07.scripts.md`：525 行
- 比較基点：`2b93cad`

## 指摘内容と根拠

`diagnose_sync()` は、読み込めない `SKILL.md` を `doctor.py` が別に報告する前提で、同期できていない写しを結果から除く。  
しかし、`doctor.py` が確かめるのは、スキルの直下にある `SKILL.md` だけである。

### 再現

独自スキルに `.agents/skills/mine/sub/SKILL.md` を加えて同期し、UTF-8 でない内容に変えた。

| コマンド | 結果 |
| :--- | :--- |
| `sync_agents.py --check` | 終了コード `1`（「同期できません」） |
| `init.py`・`upgrade.py` | 警告（「同期できません」）を示し、終了コード `0` |
| `doctor.py` | 終了コード `0`。「スキル・ワーカー同期および SKILL.md 規約は正常です」と表示し、このファイルに触れない |

変更前（`ecf430d`）の `doctor.py` は、この状態を同期のドリフトとして `ERROR` にしていた。

### 影響と根拠

- 仕様書が重ねて報告しないとするのは、同じ原因をすでに報告しているためである。この場合は、どこにも報告しない。
- AC 4 は、読み込めない `SKILL.md` のファイル名を示し、検査していない項目を「正常」と表示しないことを求める。
- スキルの下位のフォルダに `SKILL.md` を置くことは、まれである。`sync_agents.py` は知らせるため、`minor` とした。
- `SKILL.md` 以外のファイルの同期は、別のチケット（`20261229-161847-ticket-mirror-all-custom-skill-files`）の対象のため、この指摘に含めない。

### 直す案

どの案も、写しでは試していない。

- **案 1（推奨）**：`doctor.py` で、スキルの直下にない `SKILL.md` が原因の「同期できません」だけを `ERROR` にする。弱点は、`diagnose_sync()` の戻り値か、除く条件を変える必要があることである。
- **案 2**：`_plan_skills_and_overlays()` で、読み込めないことを記録する対象を、スキルの直下の `SKILL.md` だけにする。実装は小さいが、下位の `SKILL.md` は、ほかの種類のファイルと同じく、知らせずに同期先から消える。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 同期できていないのに「正常」と表示し、AC 4 を満たさないため、直す。
  - 案 1 を、`diagnose_sync()` を変えない形で採る。`doctor.py` が、スキルの下位のフォルダにある `SKILL.md` も読み込めるかを確かめ、読み込めなければ `ERROR` にする。同期先のツールがない場合も報告することは、直下の `SKILL.md` と同じ扱いのため、受け入れる。

## 修正内容

- **修正概要**：
  - `doctor.py` が、スキルの下位のフォルダにある `SKILL.md` も読み込めるかを確かめるようにした。読み込めなければ、ファイル名と修復案内を付けて `ERROR` にする。`diagnose_sync()` は変えていない。
  - 仕様書（`07.scripts.md` 5.3 節）に、この扱いを書いた。
- **確認**：指摘の再現手順で、`doctor.py` が終了コード `1` になり、`.agents/skills/mine/sub/SKILL.md` と原因を示した。自動テストに加えた。
- **関連コミット**：`fe0608b`

## 独立再確認結果

<!-- 独立コンテキストでの再確認結果、実行環境、未確認事項を記録する -->
