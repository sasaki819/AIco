---
id: planning-round1-004-doctor-aborts-on-skill-frontmatter
title: "`SKILL.md` の frontmatter を読み込めないと、直した後も `doctor.py` が診断を中止する"
status: done
created: 2026-12-29 13:12:18
updated: 2026-12-29 14:01:57
severity: major
reviewer: worker-high
---

# `SKILL.md` の frontmatter を読み込めないと、直した後も `doctor.py` が診断を中止する

## 対象

- `plan.md`（2.2 節の 4）、`plan.md:161`（検証方針の 4）
- `template/management/scripts/doctor.py:749`（カテゴリ 4 の `SKILL.md` の検査）
- 比較基点：`54cfce6 (+uncommitted)`

## 指摘内容と根拠

- 計画は、読み込めないファイルを「frontmatter に構文誤りがある記録・ノート・レビュー指摘と、UTF-8 でない Markdown ファイル」と定義する。`SKILL.md` の frontmatter の構文誤りが入っていない。
- `doctor.py` は、`.agents/skills/` のすべての `SKILL.md` を、例外を受け止めずに `parse_frontmatter()` で読む。1 件でも失敗すると、診断全体を中止し、ファイル名も出さない。不具合 4 と同じ原因である。
- 導入先が独自のスキルを置いた場合を、模擬リポジトリで確認した。

  | 独自スキルの frontmatter | `doctor.py --json` の結果 |
  | :--- | :--- |
  | `metadata:` の下に項目を入れ子にする | `YAML frontmatter のネスト構造は未対応です` だけを出して中止する |
  | `description: >` で複数行に書く | `YAML frontmatter に不正なインデントがあります` だけを出して中止する |

- どちらも YAML としては正しい書き方である。`AGENTS.md` は独自スキルの追加を認めているため、手で壊した記録よりも起きやすい。
- 計画の定義のまま実装すると、この中止が残る。`init.py` と `upgrade.py` の最後の診断も失敗し、原因のファイルがわからない。

### 推奨する直し方

- 読み込めないファイルの定義に `SKILL.md` を加え、ファイル名と理由を示して診断を続ける。検証方針の 4 にも加える。
- AIco の簡易パーサが対応していないだけの正しい YAML を、`ERROR` と `WARN` のどちらにするかも決める。少なくとも `aico-*` 以外のスキルは、`WARN` が妥当と考える。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 導入先の独自スキルが 1 件あるだけで診断全体が止まるため、直す。ファイル名と理由を示して、診断を続ける。
  - 重要度は、`aico-*` を `ERROR`、導入先の独自スキルを `WARN` とする。AIco の簡易パーサが対応していないだけで、正しい YAML のことがあるためである。
  - PyYAML を同梱して正確に検査する件は、依存の方針を変えるため、別のチケットで行う。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の 2.2 節で、対象を、診断が読むすべての Markdown ファイルに広げた。独自スキルの frontmatter を読めない場合は `WARN` とし、構文の誤りとは断定しないことも書いた。検証方針の 4 と、[index.md](../../index.md) の AC 4 も合わせて直した。正確な構文チェックは、[20261229-135147-ticket-bundle-yaml-parser-for-skill-check](../../../20261229-135147-ticket-bundle-yaml-parser-for-skill-check/index.md) に分け、対象外と判断ログに書いた。
- **確認**：`doctor.py` が読むファイルを種類ごとに 1 件ずつ壊し、`SKILL.md` のほかに、診断が止まるものとファイル名を示さないものを洗い出して、対象に加えた（[ノート](../../notes/001-reproduction-and-options.md) に記録）。
- **関連コミット**：未コミット（比較基点 `d02ac5b` からの差分）

## 独立再確認結果

- **結果**：解消（2026-12-29）
- **確認した方法**：
  - 2.2 節の 4 の対象が、診断が読むすべての Markdown ファイルに広がり、`aico-*` は `ERROR`、独自スキルは `WARN` という採否判断のとおりになった。検証方針の 4・AC 4・対象外とも合う。
  - `doctor.py` のコードと照合し、読むファイルを種類ごとに 1 件ずつ壊して実行した。ノートの表のとおり、`SKILL.md`・チケット内ノートの構文誤りと、記録・`plan.md`・一覧・`AGENTS.md`・マニュアルの文字コードの誤りで診断が中止した。計画の対象に漏れはなかった。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0（比較基点 `d02ac5b` からの未コミットの差分）
- **未確認事項**：直し方の試作（計画の段階のため、コードの照合だけを行った）、Windows での動作。
