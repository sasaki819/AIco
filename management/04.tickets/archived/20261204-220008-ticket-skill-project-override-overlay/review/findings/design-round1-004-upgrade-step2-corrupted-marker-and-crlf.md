---
id: design-round1-004-upgrade-step2-corrupted-marker-and-crlf
title: upgrade.py Step 2の既存コアSKILL.mdマーカー破損・CRLF/BOM・補助ファイルの扱い未定義
status: done
created: 2026-12-05 23:17:46
updated: 2026-12-06 00:03:14
severity: major
reviewer: Independent Design Reviewer (research)
---

# upgrade.py Step 2の既存コアSKILL.mdマーカー破損・CRLF/BOM・補助ファイルの扱い未定義

## 対象

* ファイル：`docs/03.spec/08.adoption-and-migration.md` 5.2 節 Step 2
* 比較基点：`edb91f6`

## 指摘内容と根拠

1. **破損した `AICO:OVERRIDE` マーカーを持つ既存コア `SKILL.md` の扱い**
   * 導入先既存コア `SKILL.md` の `AICO:OVERRIDE` マーカー自体が破損（`END` 欠落・重複・後続テキスト混入等）していた場合に、fail-closed（終了コード `1`）で停止するのか強制上書きするのかが未定義である。
2. **CRLF / BOM 混入時のベース比較での見落とし**
   * `installer/upgrade.py` の既存 `_extract_managed_block` は比較前に `\r\n` を `\n` へ正規化している。Step 2 のコア `SKILL.md` ベース比較でも同様に正規化してしまうと、CRLF や UTF-8 BOM が混入したコア `SKILL.md` が「無変更」と誤判定されて差し替えをスキップし、Step 5 の `doctor.py` で初めて失敗する恐れがある。
3. **コアスキル配下の非 `SKILL.md` ファイルの扱い**
   * ベース比較を行うのは `SKILL.md` のみであり、`references/` 等のその他ファイルは従来どおりミラー差し替えすることを明記すると誤解がない。

### 推奨修正案

* `docs/03.spec/08.adoption-and-migration.md` 5.2 節 Step 2 へ以下を追記する。
  * 既存コア `SKILL.md` に破損した `AICO:OVERRIDE` マーカーを検出した場合は、ファイルを変更せず終了コード `1` で停止する（fail-closed）。
  * ベース比較は UTF-8 BOM なし・LF の生バイト一致（改行コード・BOM の差異も変更ありとみなす）で行う。
  * コアスキル配下の `SKILL.md` 以外のファイル（`references/` 等）は従来どおりミラー差し替えする。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-05 人間選別）
* **理由**：実装着手前に設計仕様の曖昧さ・診断漏れ・エッジケースを仕様書へ明文化しておくことで、実装品質と安全性を担保するため。

## 修正内容

* **修正概要**：`docs/03.spec/08.adoption-and-migration.md` 5.2 節 Step 2 および `plan.md` を更新し、以下を明文化した。
  * 既存コア `SKILL.md` の `AICO:OVERRIDE` マーカー破損時はファイルを変更せず終了コード `1` で停止（fail-closed）。
  * ベース比較は UTF-8（BOM なし）・LF の生バイト一致で行い、改行コード／BOM の差異も差し替え対象とする。
  * コアスキル配下の `SKILL.md` 以外（`references/` 等）は従来どおりミラー差し替えする。
* **関連コミット**：未コミット（作業ブランチ上の未コミット差分）

## 独立再確認結果

* **判定**：解消（`done`）
* **確認根拠**：`docs/03.spec/08.adoption-and-migration.md` 5.2 節 Step 2 および `plan.md` 3 節の実物を照合し、破損マーカー時 fail-closed、UTF-8（BOM なし）・LF 生バイト比較、非 `SKILL.md` 補助ファイルの従来どおりミラー差し替えの 3 点が明記済みであることを確認。
* **実行環境**：独立再確認ワーカー（`view_file` 静的精読）＋親セッション側 Linux / Python 3.14.4
* **未確認事項**：ワーカー環境でのコマンド直接実行不可（サンドボックス制約）、実装・Windows 実機検証（次フェーズ）
