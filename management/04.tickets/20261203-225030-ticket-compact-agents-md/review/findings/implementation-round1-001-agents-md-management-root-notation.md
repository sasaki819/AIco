---
id: implementation-round1-001-agents-md-management-root-notation
title: template/AGENTS.md の管理ルートパス表記不統一と前方参照
status: done
created: 2026-12-03 23:45:06
updated: 2026-12-03 23:56:53
severity: major
reviewer: research-subagent
---

# template/AGENTS.md の管理ルートパス表記不統一と前方参照

## 対象

* 対象ファイル：`template/AGENTS.md`（L10、対比：L11・L12・L19・L20）
* 比較基点：`5f2c66c`（`main`）

## 指摘内容と根拠

L10 で `機械処理は <管理ルート>/scripts/ を使う。` とプレースホルダ表記を用いているが、「管理ルート（既定 `management/`）」の定義は直後の L11 で初めて登場するため前方参照になっている。  
また、同一ファイル内の L12（`management/01.manual/`・`templates/`・`scripts/`）、L19（`management/aico-manifest.json`・`management/index.md`）、L20（`management/01.manual/index.md`）はいずれも具象パス `management/` を用いており、L10 のみ表記方針が混在している（`installer/install.py` / `upgrade.py` には `AGENTS.md` 内パスの自動書き換え処理もない）。

* **修正提案**：L10 を `management/scripts/` へ統一し、必要に応じて「管理ルートとブランチ責務」を先に置いて既定 `management/` である旨を前出しする。

## 採否判断（人間選別）

* **採否**：採用（`in-progress`、2026-12-03 人間承認）
* **理由**：同一ファイル内のパス表記を `management/` へ統一し、前方参照を解消することで読み手と AI の誤解を防ぐため。

## 修正内容

* **修正概要**：`template/AGENTS.md` で「管理ルートとブランチ責務」（既定 `management/`）を「スキルとスクリプトの優先」の前へ移動し、スクリプト参照パスを `<管理ルート>/scripts/` から `management/scripts/` へ統一した。
* **関連コミット**：未コミット（作業ブランチ `feature/20261203-225030-ticket-compact-agents-md` の作業ツリーに反映済み）

## 独立再確認結果

* **判定**：解消（`done`、独立再確認 Round 1）
* **確認根拠**：`template/AGENTS.md` L10 で「管理ルート（既定 `management/`）」が L11 の前へ移動され、L11 も `management/scripts/` へ統一されたことを実物照合で確認。
* **実行環境・未確認事項**：Linux 独立読み取り専用ワーカー（サンドボックス接続エラーによりコマンド実行は未実施。親セッションで `unittest` 40/40 OK・`doctor.py` 9/9 OK 確認済み）。
