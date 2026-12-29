---
id: planning-round1-006-crlf-contradicts-lf-rule
title: CRLF の記録でほかの行を変えないという検証が、LF に統一する仕様と両立しない
status: in-progress
created: 2026-12-29 13:12:19
updated: 2026-12-29 13:51:07
severity: minor
reviewer: worker-high
---

# CRLF の記録でほかの行を変えないという検証が、LF に統一する仕様と両立しない

## 対象

- `plan.md:45`（2.4 節の 10）、`plan.md:165`（検証方針の 10「CRLF を含む記録でも同じであること」）
- `template/management/scripts/_lib/fs.py`（`read_text_utf8()`・`write_text_atomic()`）
- `docs/03.spec/02.records-and-templates.md:34`、`docs/03.spec/07.scripts.md:114`
- 比較基点：`54cfce6 (+uncommitted)`

## 指摘内容と根拠

- 記録の読み書きは、すべて `read_text_utf8()` と `write_text_atomic()` を通る。前者は読み込むときに、後者は書き込むときに、改行を LF に揃える。
- 不具合 10 の直し方を試作した配布原本で、56 行すべてが CRLF のチケットの `title` だけを更新すると、56 行すべてが LF になった。「変わった項目の行だけが変わること」は成り立たない。
- 仕様書は、管理ファイルを LF とする。`doctor.py` も、CRLF の記録を `ERROR` にする。CRLF を残すように直すと、仕様に反する状態が更新の後も残る。
- 計画の文からは、CRLF を残すのか、LF に直すのかが決まらない。

### 推奨する直し方

- 「CRLF の記録は、これまでどおりファイル全体を LF に揃える。改行を除くと、変わった項目の行だけが変わる」と、2.4 節と検証方針に明記する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 仕様書と両立しない読み方ができるため、直す。
  - 改行は、これまでどおりファイル全体を LF に揃え、改行を除くと、変わった項目の行だけが変わると明記する。

## 修正内容

<!-- 実施した修正の概要と関連コミットを記録する -->

## 独立再確認結果

<!-- 独立コンテキストでの再確認結果、実行環境、未確認事項を記録する -->
