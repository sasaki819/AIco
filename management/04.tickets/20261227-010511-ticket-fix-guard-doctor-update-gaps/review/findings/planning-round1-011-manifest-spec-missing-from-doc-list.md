---
id: planning-round1-011-manifest-spec-missing-from-doc-list
title: 更新する文書に、`integration_branch` を定義する `01.directory-and-naming.md` がない
status: in-progress
created: 2026-12-29 13:12:19
updated: 2026-12-29 13:51:08
severity: minor
reviewer: worker-high
---

# 更新する文書に、`integration_branch` を定義する `01.directory-and-naming.md` がない

## 対象

- `plan.md:119-130`（4 節「更新する文書」）
- `docs/03.spec/01.directory-and-naming.md:182`（`aico-manifest.json` の `integration_branch` の定義）
- 比較基点：`54cfce6 (+uncommitted)`

## 指摘内容と根拠

- 2.3 節は、`integration_branch` に使える値を新しく決める（前後の空白を不正とする）。
- マニフェストの各項目の型と制約は、`01.directory-and-naming.md` の表が定義している。`integration_branch` の行は「統合ブランチ名」だけで、使えない値を書いていない。
- 4 節の仕様書 6 件に、このファイルがない。計画どおりに進めると、値の決まりが `07`・`08` 章の動作の説明にだけ書かれ、項目の定義には残らない。

### 推奨する直し方

- 4 節に `01.directory-and-naming.md`（`integration_branch` に使える値）を加え、ステップ一覧の「仕様書 6 件」を 7 件に直す。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 使える値の決まりが、項目の定義に残らないため、直す。
  - 更新する仕様書に `01.directory-and-naming.md` を加える。

## 修正内容

<!-- 実施した修正の概要と関連コミットを記録する -->

## 独立再確認結果

<!-- 独立コンテキストでの再確認結果、実行環境、未確認事項を記録する -->
