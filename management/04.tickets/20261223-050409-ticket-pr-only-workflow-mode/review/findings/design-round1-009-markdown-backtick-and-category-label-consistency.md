---
id: design-round1-009-markdown-backtick-and-category-label-consistency
title: 02.records-and-templates.md 見出しの識別子表記と 07.scripts.md の Category 番号対応が不統一
status: done
created: 2026-12-25 09:37:36
updated: 2026-12-25 21:07:57
severity: minor
reviewer: worker-high
---

# 02.records-and-templates.md 見出しの識別子表記と 07.scripts.md の Category 番号対応が不統一

## 対象

- `docs/03.spec/02.records-and-templates.md`（L236、L260）
- `docs/03.spec/07.scripts.md`（L377、L400、L402、L407、L413、L456、L477、L479）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **見出し内の技術識別子のコードスパン漏れ**：`docs/03.spec/02.records-and-templates.md` L236（`### 4.1. 直接コミット型（local-update）の動的生成仕様`）および L260（`### 4.2. PR 型（pr-only）における一覧 5 ファイルの静的案内文固定`）で、設定値識別子 `local-update`・`pr-only` がバッククォートで囲まれていない。`docs/03.spec/04.branching.md` L31・L38 等（`` `local-update` `` / `` `pr-only` ``）と表記が不統一であり、`aico-write-markdown` 第 2 節（コードスパンは技術的識別子や入力値に使う）に沿っていない。
- **`Category N` 表記と 5.3 節テーブルの対応未明記**：`docs/03.spec/07.scripts.md` の L377、L400、L402、L407、L413、L456、L477、L479 では `Category 1〜6`・`Category 2`・`Category 6`・`Category 7` といった英語＋番号表記が使用されている一方、5.3 節の検査カテゴリ表には番号列がなく日本語カテゴリ名（「実行環境」「マニフェスト・ワーカー設定」等）のみ記載されている。
- **改善案**：`02.records-and-templates.md` L236・L260 の `local-update` / `pr-only` をコードスパンで囲み、`07.scripts.md` 5.3 節の検査カテゴリ列へ番号を添えるか（例：`1. 実行環境` 〜 `7. 一覧鮮度・リンク・Markdown構造`）、本文参照の表記を統一すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-25）
- **理由**：見出し内の技術識別子コードスパン統一と `07.scripts.md` 5.3 節の `Category 1〜7` 番号対応の明確化により、仕様書の可読性と規約準拠を高めるため修正する。

## 修正内容

- **修正概要**：`docs/03.spec/02.records-and-templates.md` 4.1 節・4.2 節見出しの `local-update`・`pr-only` をコードスパンで囲み、`docs/03.spec/07.scripts.md` 5.3 節検査カテゴリ一覧テーブル第 1 列へ `1. 実行環境` 〜 `7. 一覧鮮度・リンク・Markdown構造` の番号を付与して本文の `Category 1`〜`Category 7` 参照と一対一対応させた。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-pr-only-workflow-mode` 上、比較基点 `4729985` からの差分）

## 独立再確認結果

- **判定**：解消（`done`）
- **照合内容**：`docs/03.spec/02.records-and-templates.md` 4.1 節・4.2 節見出しの `local-update`・`pr-only` がコードスパン化され、`docs/03.spec/07.scripts.md` 5.3 節検査カテゴリ一覧表の第 1 列に `1. 実行環境` 〜 `7. 一覧鮮度・リンク・Markdown構造` が付与されて本文の `Category 1`〜`Category 7` 参照と一対一対応していることを確認した。あわせて修正対象 6 文書の UTF-8（BOM なし）・LF 改行・H1 単一・見出しレベル飛び 0 件・コードブロック言語指定漏れ 0 件・相対リンク切れ 0 件（固定案内文コードブロック内サンプル除く）および常体統一を確認した。
- **実行環境**：Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8
- **未確認事項**：設計レビュー再確認のため実装変更・自動テスト実行・Windows 11 検証は未実施。対象外周辺文書および Part 2 範囲の本文更新は未照合。
