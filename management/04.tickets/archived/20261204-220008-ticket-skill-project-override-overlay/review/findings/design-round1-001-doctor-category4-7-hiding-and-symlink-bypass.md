---
id: design-round1-001-doctor-category4-7-hiding-and-symlink-bypass
title: doctor.py カテゴリ4〜7のエラー隠蔽・重複報告とcustom/skillsシンボリックリンク除外バイパス
status: done
created: 2026-12-05 23:17:46
updated: 2026-12-06 00:03:14
severity: critical
reviewer: Independent Design Reviewer (research)
---

# doctor.py カテゴリ4〜7のエラー隠蔽・重複報告とcustom/skillsシンボリックリンク除外バイパス

## 対象

* ファイル：`docs/03.spec/07.scripts.md` 5 節（カテゴリ 4〜7）、関連 `docs/03.spec/06.skills.md` 1.6 節
* 比較基点：`edb91f6`

## 指摘内容と根拠

1. **カテゴリ 4 での後続エラー隠蔽とカテゴリ 5 との重複**
   * 既存の `template/management/scripts/doctor.py`（L387-397）では、カテゴリ 4 が `check_sync_drift(ctx, only="all")`（内部で `plan_sync()`）を直接呼び出している。一方、`plan_sync()` は入力ガード違反や既存 `SKILL.md` の `AICO:OVERRIDE` マーカー破損時に fail-closed で即座に例外送出・停止する仕様である。
   * このまま実装すると、1 件のオーバーレイ入力ガード違反または 1 件の `SKILL.md` マーカー破損で `check_sync_drift()` 全体が中断し、後続ファイルのエラー／警告やワーカー定義・`CLAUDE.md`・他スキルの同期ドリフトが隠蔽される。
2. **カテゴリ 6・7 における `custom/skills/` シンボリックリンク除外バイパスと二重報告**
   * 既存の `doctor.py`（L516-524・L770-776）では `ctx.management_root.rglob("*.md")` でシンボリックリンクを追跡し、`templates/` 除外も `md.resolve().relative_to(templates_dir)` で判定している。
   * `custom/skills/` の除外を同様に `resolve()` ベースで行うと、`custom/skills/` 内のシンボリックリンク（リポジトリ内別領域やリポジトリ外を指すもの）が除外をすり抜けてカテゴリ 6・7 に直接読み込まれるリスクがある。またカテゴリ 6 から `custom/skills/` を除外しないと UTF-8 BOM／CRLF がカテゴリ 4 とカテゴリ 6 で二重報告される。

### 推奨修正案

* `docs/03.spec/07.scripts.md` 5 節へ以下を明記する。
  * `<management_root>/custom/skills/` 配下は **`resolve()` 前の論理パス**でカテゴリ 6（文字コード・改行検査）およびカテゴリ 7（リンク・Markdown 構造検査）の対象外とし、`custom/skills/` に対するリンク検証・UTF-8／LF・禁止マーカー・`# H1` 検査はカテゴリ 4 の専用検証へ一元化する。
  * `doctor.py` カテゴリ 4 は `custom/skills/` の各ファイルを独立検証して全件の `ERROR` / `WARN` を収集し、一部オーバーレイのガード違反や一部 `SKILL.md` のマーカー破損があっても後続ファイルやワーカー定義・`CLAUDE.md`・他スキルの同期ドリフト検査を中断しないこと。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-05 人間選別）
* **理由**：実装着手前に設計仕様の曖昧さ・診断漏れ・エッジケースを仕様書へ明文化しておくことで、実装品質と安全性を担保するため。

## 修正内容

* **修正概要**：`docs/03.spec/07.scripts.md` 5 節および `plan.md` を更新し、以下を明文化した。
  * `<management_root>/custom/skills/` 配下を `resolve()` 前の論理パスでカテゴリ 6（UTF-8/LF）およびカテゴリ 7（リンク・Markdown 構造）の対象外とし、`custom/skills/` 検証をカテゴリ 4 へ一元化。
  * カテゴリ 4 は一部オーバーレイの入力ガード違反や一部 `SKILL.md` のマーカー破損があっても後続ファイルやワーカー・`CLAUDE.md`・他スキル同期検証を中断せず全件収集し、`SKILL.md` の `AICO:OVERRIDE` 破損報告自体はカテゴリ 5 へ集約して二重報告を防ぐ仕様とした。
* **関連コミット**：未コミット（作業ブランチ上の未コミット差分）

## 独立再確認結果

* **判定**：解消（`done`）
* **確認根拠**：`docs/03.spec/07.scripts.md` 5 節（カテゴリ 4〜7）および `plan.md` 2 節の実物を照合し、`resolve()` 前論理パスでのカテゴリ 6・7 除外、カテゴリ 4 への一元化と非中断全件収集、`SKILL.md` の `AICO:OVERRIDE` 破損報告のカテゴリ 5 集約が反映済みであることを確認。
* **実行環境**：独立再確認ワーカー（`view_file` 静的精読）＋親セッション側 Linux / Python 3.14.4（`doctor.py` OK=9/WARN=0/ERROR=0、`tests/test_user_guide.py` 6/6 OK）
* **未確認事項**：ワーカー環境でのコマンド直接実行不可（サンドボックス制約）、実装・Windows 実機検証（次フェーズ）
