---
id: design-round2-001-spec05-and-plan-warn-wording-sync
title: 05.agent-config.md 3.2節およびplan.mdのWARN条件・改行表記の同期漏れ
status: done
created: 2026-12-06 00:03:14
updated: 2026-12-06 00:29:14
severity: minor
reviewer: Independent Design Recheck Reviewer (research)
---

# 05.agent-config.md 3.2節およびplan.mdのWARN条件・改行表記の同期漏れ

## 対象

* ファイル：`docs/03.spec/05.agent-config.md` 3.2 節（L77）、`management/04.tickets/20261204-220008-ticket-skill-project-override-overlay/plan.md`（1 節・ステップ一覧・判断ログ）
* 比較基点：`edb91f6`

## 指摘内容と根拠

1. **`docs/03.spec/05.agent-config.md` 3.2 節（L77）の `WARN` 列挙の同期漏れ**
   * `06.skills.md` 1.6 節および `07.scripts.md` 4.4 / 5 節へ反映した Round 1 指摘 003・005 の表現に対し、`05.agent-config.md` L77 に「サブディレクトリ／非 `.md`（`.gitkeep` 除く）」が欠落しており、「空または空白のみファイル」「コードフェンス外の `# H1` 行」へも未統一である。
2. **`plan.md` の軽微な同期漏れ・記法崩れ**
   * ステップ一覧のステップ 4 が「Category 7 除外」のみ（同文書 2 節および `07.scripts.md` 5 節は Category 6・7 双方から `resolve()` 前論理パスで除外）。
   * 1 節 L21 が「空白のみになった」（2 節は「空または空白のみ」）。
   * 1 節・判断ログでインラインコードの改行表記とすべき箇所に実改行が混入し文が分断されている。

### 推奨修正案

* `docs/03.spec/05.agent-config.md` L77 を「サブディレクトリ／非 `.md`（`.gitkeep` 除く）・存在しない／廃止済み／非 `aico-*`／無効化済みスキル向けオーバーレイ・空または空白のみファイル・コードフェンス外の `# H1` 行混入は警告（`WARN`）として報告する」へ統一する。
* `plan.md` の該当箇所を「Category 6・7 除外」「空または空白のみになった」「`\n`」へ修正する。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-06 人間選別）
* **理由**：仕様書間の表現統一および `plan.md` の改行表記崩れを解消するため。

## 修正内容

* **修正概要**：`docs/03.spec/05.agent-config.md` 3.2 節（L77）の `WARN` 列挙へ「サブディレクトリ／非 `.md`（`.gitkeep` 除く）」「空または空白のみファイル」「コードフェンス外の `# H1` 行」を同期反映し、`plan.md` のステップ 4（Category 6・7 除外）・1 節（「空または空白のみ」）・1 節および判断ログのインラインコード `` `\n` `` の実改行混入を修正した。
* **関連コミット**：未コミット（作業ブランチ上の未コミット差分）

## 独立再確認結果

* **判定**：解消（`done`、2026-12-06、Independent Design Round2 Recheck Reviewer）
* **確認根拠**：
  * `docs/03.spec/05.agent-config.md` 3.2 節（L77）に「サブディレクトリ／非 `.md`（`.gitkeep` 除く）・存在しない／廃止済み／非 `aico-*`／無効化済みスキル向けオーバーレイ・空または空白のみファイル・コードフェンス外の `# H1` 行混入は警告（`WARN`）として報告する。」が反映され、`06.skills.md` 1.6 節および `07.scripts.md` 4.4 / 5 節と完全整合していることを実物で確認。
  * `plan.md` のステップ 4（L56：`Category 6・7 除外（resolve() 前論理パス）`）、1 節（L20：`空または空白のみになった`）、1 節（L10・L20・L21）および判断ログ（L73）のインラインコード `` `\n` `` が実改行分断なく正しく記述されていることを確認。
  * 副次影響・記法崩れ・禁止語混入なし、新規指摘 0 件。
* **実行環境**：独立コンテキストの読み取り専用ワーカー（`view_file` による直接精読。親セッション側 Linux / Python 3.14.4 にて `doctor.py --json` OK=9/WARN=0/ERROR=0・`tests/test_user_guide.py` 6/6 OK を確認済み）
* **未確認事項**：ワーカー環境でのコマンド直接実行不可（サンドボックス制約）、実装および Windows 実機検証（次フェーズ）
