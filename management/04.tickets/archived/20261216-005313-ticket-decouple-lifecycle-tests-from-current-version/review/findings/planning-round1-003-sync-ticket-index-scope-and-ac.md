---
id: planning-round1-003-sync-ticket-index-scope-and-ac
title: index.md と plan.md 間の対象テスト数・行範囲・AC 表記の不整合
status: done
created: 2026-12-16 09:49:08
updated: 2026-12-16 12:54:33
severity: minor
reviewer: Independent Plan Reviewer (worker-high)
---

# index.md と plan.md 間の対象テスト数・行範囲・AC 表記の不整合

## 対象

- `management/04.tickets/20261216-005313-ticket-decouple-lifecycle-tests-from-current-version/index.md`（22–26・33–34 行目）
- `management/04.tickets/20261216-005313-ticket-decouple-lifecycle-tests-from-current-version/plan.md`（5–10 行目）
- 比較基点：`main`（`047fdc6`）

## 指摘内容と根拠

- **問題点**：`plan.md` は `tests/` 横断調査後の対象を `tests/test_lifecycle.py` の **4 テスト**（1196–1292 行目、1293–1315 行目、1316–1442 行目、1444–1584 行目）および負系 3 箇所のアサート追加と定義している一方、`index.md` は起票時点の「対象 3 テスト（1 件目の行範囲 `1200–1240`）・AC #1 対象 3 テスト・AC #2 は 1 テストのみ」の記載のままであり、件数・行範囲・AC 表記に不整合がある。
- **実物に基づく根拠**：クロージング時に `index.md` の AC を照合するため、調査結果を受けて確定した 4 テストの範囲・行番号（1196–1292 行目と 1444–1584 行目の追加）および負系アサート対象（テスト 2・テスト 3 サブケース 4・5）を `index.md` と `plan.md` の間で同期させる必要がある。
- **修正案**：`index.md` の `## 概要`（対象 4 テスト列挙・行範囲補正）および `## AC（受け入れ条件）`（AC #1 の 4 テスト反映・AC #2 への負系 3 箇所記載、または `plan.md` 側への AC #3 由来補記）を同期する。

## 採否判断（人間選別）

- 採用（`in-progress`）：2026-12-16 人間判断により採用。`index.md` の概要・対象 4 テスト・行範囲および AC 表記を `plan.md` の調査確定内容へ同期する。

## 修正内容

- `index.md` の `## 概要`（対象 4 テスト・行範囲 `1196–1292` / `1293–1315` / `1316–1442` / `1444–1584`）および `## AC（受け入れ条件）`（AC #1 の 4 テスト反映・AC #2 の負系 3 箇所反映）を `plan.md` の調査確定内容と同期した（作業ブランチ上の未コミット変更として反映済み）。

## 独立再確認結果

- **判定**：解消（2026-12-16、`Independent Plan Recheck Reviewer (worker-high)` による実物照合）
- **照合根拠**：`index.md` 22–26 行目（対象 4 テストおよび正確行範囲）と 34–35 行目（AC #1 の対象 4 テスト反映・AC #2 の負系 3 箇所反映）が `plan.md` 6–10・17 行目および実コードと整合していることを確認。
- **実行環境**：Linux `7.0.0-48-generic` / `Python 3.14.4` / `uv 0.13.8`（`uv run` 実行系 `Python 3.13.18`） / `git 2.53.0` / `doctor --strict`（`OK=9 / WARN=0 / ERROR=0`）
- **未確認事項**：改修コードへの実適用と `unittest` / 仮想将来版 `9.9.9` 実行（実装フェーズで実施予定）、Windows 11 実機検証（`v0.4.0` リリース手順 4 へ委譲）
