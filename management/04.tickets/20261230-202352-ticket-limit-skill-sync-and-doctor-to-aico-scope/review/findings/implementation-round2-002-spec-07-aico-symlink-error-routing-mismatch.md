---
id: implementation-round2-002-spec-07-aico-symlink-error-routing-mismatch
title: 仕様書 07 の L353 と L520 にある aico-* シンボリックリンク異常の振分け・検知範囲記述が実実装と不一致である
status: done
created: 2026-12-31 02:03:20
updated: 2026-12-31 09:02:00
severity: minor
reviewer: worker-high
---

# 仕様書 07 の L353 と L520 にある aico-* シンボリックリンク異常の振分け・検知範囲記述が実実装と不一致である

## 対象

- `docs/03.spec/07.scripts.md`（L353, L520）
- 比較基点：`4f9e40a`（作業ツリー上の未コミット差分を対象）

## 指摘内容と根拠

`implementation-round1-003` で `docs/03.spec/05.agent-config.md` L52/70/84 および `docs/03.spec/07.scripts.md` L502 は実実装と一致したが、`docs/03.spec/07.scripts.md` の別行 2 箇所に以下の記述不一致が残っている。

1. **L520（「対象スキルの範囲」におけるシンボリックリンク検知範囲の記述過大）**：  
   「`aico-*` 配下のネストされたファイルやその他ファイルが読込不可・シンボリックリンク異常である場合は同期検証（`plan.errors`）として報告し」と記述している。  
   しかし実実装の `iter_skill_files()`（`_lib/agents_sync.py` L667-684）は `if entry.is_symlink(): continue` でネスト・その他ファイルのシンボリックリンクをスキップする。  
   Linux 一時ディレクトリでの最小再現でも、`.agents/skills/aico-review/references/link.md` を破損シンボリックリンクとした場合 `doctor.py` は終了コード `0` で無報告となり、`.agents/skills/aico-review/sub/SKILL.md` を破損シンボリックリンクとした場合も `plan.errors == []`・`plan.skill_md_errors == []` であった。
2. **L353（`sync_agents.py` の `skill_md_errors` / `errors` 振分け記述の不一致）**：  
   「トップレベル `aico-<name>/SKILL.md` のみを `skill_md_errors` へ入れ、ネスト `SKILL.md` を含むその他の `aico-*` 配下読込不可ファイルおよび `SKILL.md` シンボリックリンク異常は `errors` へ振分ける」と記述している。  
   しかし実実装（`_lib/agents_sync.py` L827-835）では、コアスキルのトップレベル `SKILL.md` シンボリックリンク異常は `plan.skill_md_errors` へ追加される（`aico-review/SKILL.md` の破損シンボリックリンク再現で `plan.errors == []`・`plan.skill_md_errors == [('.agents/skills/aico-review/SKILL.md', ['シンボリックリンクは許可されていません'])]` を確認）。  
   またオプショナルスキルのトップレベル `SKILL.md` シンボリックリンクは、`plan_sync()` 上で `deletes`・`writes` による削除および退避原本からの再展開対象となり、`plan.errors` には入らない（`aico-archive/SKILL.md` の破損シンボリックリンク再現で `plan.errors == []`・`deletes` および `writes` 対象化を確認）。

推奨修正：

- `docs/03.spec/07.scripts.md` L520 から「・シンボリックリンク異常」を削除し、`plan.errors` へ報告されるのは読込不可ファイルであること、`scripts`・禁止拡張子・トップレベル `SKILL.md` のシンボリックリンクのみがエラー検知対象であることを実実装に合わせて明記すること。
- `docs/03.spec/07.scripts.md` L353 の `skill_md_errors` / `errors` 振分け記述を、コアスキル `SKILL.md` シンボリックリンク異常は `skill_md_errors`、オプショナルスキル `SKILL.md` シンボリックリンクは削除・再展開対象である実実装に一致させること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-31 人間承認）
- **理由**：仕様書 `07.scripts.md` L353・L520 の記述を実実装の振る舞いと完全に一致させるため。

## 修正内容

- `docs/03.spec/07.scripts.md` L353 の `skill_md_errors` / `errors` 振分け記述を、トップレベル `aico-<name>/SKILL.md` の読込不可およびコアスキル `SKILL.md` のシンボリックリンク異常は `skill_md_errors`、オプショナルスキル `SKILL.md` のシンボリックリンクは削除・再展開対象、ネスト `SKILL.md` を含むその他の `aico-*` 配下読込不可ファイルは `errors` とする実実装に一致させた。
- `docs/03.spec/07.scripts.md` L520 から「・シンボリックリンク異常」の過大記述を削除し、`plan.errors` へ報告されるのは読込不可ファイルであり、シンボリックリンク異常としてエラー検知するのは `scripts`・禁止拡張子（`.py`/`.sh`/`.bat`/`.ps1`）・トップレベル `SKILL.md` のみであることを明記した（未コミット）。

## 独立再確認結果

- **判定**：解消確認（`done`、2026-12-31 実施）
- **確認結果**：
  - `docs/03.spec/07.scripts.md` L353 の記述が、トップレベル `aico-<name>/SKILL.md` の読込不可およびコアスキル `SKILL.md` のシンボリックリンク異常は `skill_md_errors`、オプショナルスキル `SKILL.md` のシンボリックリンクは削除・再展開対象、ネスト `SKILL.md` を含むその他の `aico-*` 配下読込不可ファイルは `errors` へ振分ける内容へ更新され、`_lib/agents_sync.py` 実実装と一致することを確認した。
  - `docs/03.spec/07.scripts.md` L524（起票時点の旧表記 L520 に該当する `- **対象スキルの範囲**：` 箇条書き）から「・シンボリックリンク異常」が削除され、`plan.errors` へ報告されるのは読込不可ファイルであり、シンボリックリンク異常としてエラー検知するのは `scripts`・禁止拡張子（`.py`/`.sh`/`.bat`/`.ps1`）・トップレベル `SKILL.md` のみと明記されたことを確認した。
  - Linux 一時ディレクトリでの最小再現（コア `SKILL.md` symlink、有効／無効オプショナル `SKILL.md` symlink、`references/link.md` symlink、`sub/SKILL.md` symlink、`sub/SKILL.md` 非 UTF-8、`references/bad.md` 非 UTF-8、有効オプショナル `SKILL.md` symlink＋退避原本破損、有効オプショナル `references/link.md` 原本外 symlink）で、仕様書記述どおりの `plan.errors`・`plan.skill_md_errors`・`deletes`・`writes` および `doctor.py` Category 4 出力を確認した。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・実物照合＋最小再現＋関連単体テスト 18 件通過）
- **未確認事項**：全自動テストスイート・Windows 11（管理者／通常権限）実機テスト・Windows ジャンクション（`Path.is_junction`）挙動・`tools/aico doctor --strict`・各 AI ツール実機動作確認は未実施（修正差分は未コミット・`4f9e40a` 基点）。
