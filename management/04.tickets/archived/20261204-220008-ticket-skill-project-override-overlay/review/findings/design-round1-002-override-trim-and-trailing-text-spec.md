---
id: design-round1-002-override-trim-and-trailing-text-spec
title: override本文トリム定義・終端改行およびAICO:OVERRIDE:END後続テキストの扱い未定義
status: done
created: 2026-12-05 23:17:46
updated: 2026-12-06 00:03:14
severity: major
reviewer: Independent Design Reviewer (research)
---

# override本文トリム定義・終端改行およびAICO:OVERRIDE:END後続テキストの扱い未定義

## 対象

* ファイル：`docs/03.spec/06.skills.md` 1.6 節、`docs/03.spec/01.directory-and-naming.md` 3.2 節
* 比較基点：`edb91f6`

## 指摘内容と根拠

1. **トリム規則と終端改行の曖昧さ**
   * `06.skills.md` 1.6 節の `<override_body_lf_trimmed>` は、先頭・末尾の空行／空白のみ行の除去なのか、文字単位の `.strip()` なのかが未定義である。文字単位の `.strip()` を使うと先頭行インデントや最終行の強制改行（末尾半角スペース 2 つ）が削られる。
   * 注入後ファイル最終行 `<!-- AICO:OVERRIDE:END -->` が単一 `\n` 終端であることも明記されていない。
2. **`<!-- AICO:OVERRIDE:END -->` 後続テキストの扱い**
   * `01.directory-and-naming.md` 3.2 節の「マーカー外は一切変更しない」規定と、`06.skills.md` 1.6 節の「末尾注入・単一 `\n` 終端復元」規定の境界で、`<!-- AICO:OVERRIDE:END -->` の後ろに非空白テキストが存在する（またはファイル途中に置かれた）場合の挙動が未定義である。

### 推奨修正案

* `docs/03.spec/06.skills.md` 1.6 節（および `01.directory-and-naming.md` 3.2 節）へ以下を明記する。
  * `<override_body_lf_trimmed>` は「先頭・末尾の空行および空白のみ行を除去し、行内の先頭インデント・行末スペースは保持した本文」とし、注入ブロック全体は `<!-- AICO:OVERRIDE:END -->\n`（単一 `\n` 終端）で終える。
  * `AICO:OVERRIDE` ブロックは `SKILL.md` 末尾のみ許容し、`<!-- AICO:OVERRIDE:END -->` 以降に空行以外の文字が存在する場合はマーカー破損（`ERROR`、fail-closed）として扱う。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-05 人間選別）
* **理由**：実装着手前に設計仕様の曖昧さ・診断漏れ・エッジケースを仕様書へ明文化しておくことで、実装品質と安全性を担保するため。

## 修正内容

* **修正概要**：`docs/03.spec/06.skills.md` 1.6 節、`docs/03.spec/01.directory-and-naming.md` 3.2 節、`docs/03.spec/07.scripts.md` 4.4 / 5 節、および `plan.md` を更新し、以下を明文化した。
  * `<override_body_lf_trimmed>` を「先頭・末尾の空行および空白のみ行を除去し、行内の先頭インデント・行末スペースを保持した本文」と定義し、最終行 `<!-- AICO:OVERRIDE:END -->` を単一 `\n` 終端とする仕様を明記。
  * `<!-- AICO:OVERRIDE:END -->` 以降に空行以外の文字が存在する場合はマーカー破損（`ERROR`、fail-closed）として扱う仕様を明記。
* **関連コミット**：未コミット（作業ブランチ上の未コミット差分）

## 独立再確認結果

* **判定**：解消（`done`）
* **確認根拠**：`docs/03.spec/06.skills.md` 1.6 節、`01.directory-and-naming.md` 3.2 節、`07.scripts.md` 4.4 / 5 節、`08.adoption-and-migration.md` 5.2 節、`plan.md` 1 節の実物を照合し、行単位トリム・行内インデント／行末スペース保持・単一 LF 終端・`END` 後続非空白テキストの破損（`ERROR`）規定が整合反映済みであることを確認。
* **実行環境**：独立再確認ワーカー（`view_file` 静的精読）＋親セッション側 Linux / Python 3.14.4
* **未確認事項**：ワーカー環境でのコマンド直接実行不可（サンドボックス制約）、実装・Windows 実機検証（次フェーズ）
