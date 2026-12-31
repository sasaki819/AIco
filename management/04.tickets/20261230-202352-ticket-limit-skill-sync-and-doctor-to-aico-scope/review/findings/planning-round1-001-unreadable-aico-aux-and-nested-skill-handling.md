---
id: planning-round1-001-unreadable-aico-aux-and-nested-skill-handling
title: aico-* 読込不可ファイルの計上時期・ネスト SKILL.md 分類・修復案内に漏れがある
status: done
created: 2026-12-30 22:44:48
updated: 2026-12-30 23:18:14
severity: major
reviewer: worker-high
---

# aico-* 読込不可ファイルの計上時期・ネスト SKILL.md 分類・修復案内に漏れがある

## 対象

<!-- 対象ファイル・行範囲・比較基点を記載する -->

- `management/04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/plan.md`（L12, L17）
- `management/04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/notes/001-impact-analysis.md`（L21）
- `template/management/scripts/_lib/agents_sync.py`（L675-685, L725-775, L800-820, L1085-1091, L1174-1182）
- `template/management/scripts/doctor.py`（L280-296, L768-805）
- 比較基点：`4f9e40a`（チケット配下の未コミット `plan.md` および `notes/001-impact-analysis.md` を対象）

## 指摘内容と根拠

<!-- 問題点と仕様・実物に基づく根拠を記載する -->

`aico-*` スキル配下の読込不可ファイルを `plan.errors` / `plan.skill_md_errors` へ記録する方針に、以下 3 点の漏れがある。

1. **無効化済み・孤児オプショナルスキルの自己修復阻害**：  
   現行 `_plan_skills_and_overlays()`（`agents_sync.py` L677-684）は、`opt_map[skill_name]` を確認する前に `.agents/skills/` 配下を走査している。  
   この走査段階で `aico-*` の読込不可ファイルを無条件に `plan.errors` または `plan.skill_md_errors` へ計上すると、`optional_skills` で無効化済みの `aico-*` スキル残存破損ファイルや、有効オプショナルスキル配下の余剰孤児破損ファイル（原本マップで置換・削除すべき対象）でも `sync_agents.py` が fail-closed で停止し、`doctor.py` でも「無効スキル残存」と重複エラーになる。  
   エラー計上は、オプショナルスキルの展開・無効化削除およびコアスキル処理を反映した後の `effective_skills` に残る同期対象ファイル（コアスキルおよび原本異常等で保留された有効オプショナルスキル）へ限定すべきである。

2. **ネスト `SKILL.md` の `doctor.py` 取りこぼし**：  
   `plan.md` L17 は `doctor.py` Category 4 の非トップ `SKILL.md` 検査ループ（L769-776）を撤去する方針としている。  
   一方で、現行 `agents_sync.py` L682 のようにファイル名（`p.name == "SKILL.md"`）だけで `plan.skill_md_errors` へ振分けると、`.agents/skills/aico-review/sub/SKILL.md` のようなネスト `SKILL.md` が読込不可の場合に `diagnose_sync()` が `plan.skill_md_errors` を除外し、`doctor.py` のトップレベル走査にも掛からず無報告で通過する。  
   トップレベル（`aico-<name>/SKILL.md`）のみ `plan.skill_md_errors` へ入れ、ネスト `SKILL.md` を含むその他の読込不可ファイルは `plan.errors` へ計上する区別を明記する必要がある。

3. **`doctor.py` `_sync_error_remediation()` のフォールスルー**：  
   現行 `_sync_error_remediation()`（`doctor.py` L280-296）には `.agents/skills/aico-*` の読込不可エラーに対する分岐がない。  
   そのため、`plan.errors` へ積まれた補助ファイルの読込不可エラーに「`aico-manifest.json` やテンプレートを確認してください」という的外れな修復案内が付く。  
   `_ENCODING_REMEDIATION` または `tools/aico update` を案内する分岐の追加を計画へ含める必要がある。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-30 人間承認）
- **理由**：無効化済みオプショナルスキルの自己修復阻害・ネスト `SKILL.md` 取りこぼし・`_sync_error_remediation()` 案内漏れはいずれも実装前に計画へ明記すべき妥当な指摘であるため。

## 修正内容

- `plan.md` 第 1 節・ステップ 3 および `notes/001-impact-analysis.md` 第 1 節へ、読込不可ファイルの最終 `effective_skills` 確定後計上、トップレベル `aico-<name>/SKILL.md` のみ `plan.skill_md_errors`・その他（ネスト `SKILL.md` 含む）を `plan.errors` とする振分け、および `doctor.py` `_sync_error_remediation()` への分岐追加を明記した（作業ツリー上・未コミット）。

## 独立再確認結果

- **判定**：解消（`status: done`、2026-12-30）
- **確認結果**：
  - `plan.md` 第 1 節・ステップ 3 および `notes/001-impact-analysis.md` 第 1 節で、初期走査での番兵保持と最終 `effective_skills` 残存分のみのエラー計上（重複防止込み）が明記されている。
  - トップレベル `aico-<name>/SKILL.md` のみを `plan.skill_md_errors` とし、ネスト `SKILL.md` を含むその他の `aico-*` 配下読込不可ファイルを `plan.errors` へ計上する振分けが明記されている。
  - `doctor.py` `_sync_error_remediation()`（L280-296）への `.agents/skills/aico-` 配下読込不可エラー向け修復案内追加が明記されている。
  - 実装時の補足として、有効オプショナルスキルの `marker_corrupted` 経路やコアスキル `SKILL.md` 読込不可経路で既に `plan.skill_md_errors` へ登録済みのファイルは、最終 `effective_skills` 残存走査で二重計上しないよう注意すること。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・静的実物照合）
- **未確認事項**：計画再確認のため実装・自動テスト（Linux / Windows 11）・`tools/aico doctor --strict`・AI ツール実機動作確認は未実施。`plan.md` および `notes/001-impact-analysis.md` はコミット前の作業ツリー差分（`4f9e40a` 基点）。
