# 作業計画

## 合意した仕様

* **目的**：配布原本 `template/AGENTS.md`（AIco 管理ブロック内：現行 70 行・3,476 文字）から重複記述と冗長表現を削り、必須ガードレールを維持したままコンパクト化（24 行・約 1,150 文字 / 約 67% 削減）する。
* **構成変更（2 章立てへ簡素化）**：
  * **第 1 章「基本原則とガードレール」**：AI 主導・人間判断、スキルとスクリプトの優先、管理ルートとブランチ責務、AIco 由来領域の保護とマーカー外追記、進行案内と選択肢提示（推奨案先頭・2〜4 件・通常 Markdown 番号付き）、スコープ外課題分離・検証前完了禁止・テスト緩和禁止、最小コンテキスト原則を 7 項目に凝縮する。
  * **第 2 章「作業開始時の確認と参照先」**：AIco の管理作業を開始・再開する際の実物照合（`management/aico-manifest.json`・現在ブランチ・`management/index.md`・`aico-ticket-status`・未統合進捗の注意）と、`management/01.manual/index.md` への 1 リンク集約（初見ユーザー案内指示を含む）を記載する。
* **削除・外部化する重複要素**：
  * 旧第 3 章「工程別スキル案内表」（21 行テーブル）は削除し、4 ツール標準のスキル自動認識（`SKILL.md` の `name` / `description`）および `management/01.manual/03.cheatsheet.md` へ委譲する。
  * 旧第 4 章「ユーザーガイド・マニュアルへの参照」（6 リンク）は `management/01.manual/index.md` の 1 リンクへ集約する。
* **整合更新対象**：
  * `template/AGENTS.md`
  * `docs/03.spec/05.agent-config.md`（2.1 節の記載要素を 2 要素構成へ更新）
  * `docs/02.policy/06.agent-and-skills.md`（1 節表・2 節の案内表記を整合更新）
  * `tests/test_user_guide.py`（`test_template_agents_md_links_exist_in_manual` を目次 1 リンク集約仕様へ更新）
* **対象外**：
  * ルート直下の `AGENTS.md` マーカー内（配布原本と運営領域の分離規約に従い手作業改造しない）。
  * `.agents/refs/` の新設および `@` 参照分離（4 ツール非互換・トークン非削減のため不採用）。

## ステップ一覧

* [x] Step 1：`template/AGENTS.md` を合意済みの 2 章・24 行構成へ更新する
* [x] Step 2：`docs/03.spec/05.agent-config.md`（2.1 節）を新構成へ整合更新する
* [x] Step 3：`docs/02.policy/06.agent-and-skills.md`（1 節・2 節）の表記を整合更新する
* [x] Step 4：`tests/test_user_guide.py` の `template/AGENTS.md` リンク検証テストを更新する
* [x] Step 5：自動テスト（`python3 -m unittest discover -s tests -v`）、`uv run management/scripts/doctor.py`、文字数・行数・UTF-8/LF・ルート `AGENTS.md` 未改変を検証し、結果を記録する

## 検証方針

* **自動テスト**：`python3 -m unittest discover -s tests -v` を実行し、全件通過を確認する。
* **診断**：`uv run management/scripts/doctor.py` を実行し、`ERROR=0`・`WARN=0` を確認する。
* **実物検証**：`template/AGENTS.md` の行数・文字数・マーカー整合・UTF-8（BOM なし）/ LF 改行、および `git diff -- AGENTS.md` が空であること（ルート直下 `AGENTS.md` 未改変）を確認する。
* **対象環境**：ローカル Linux 環境（Python 3.14 / `uv`）。

## 判断ログ

* **2026-12-03：`.agents/refs/` 本体分離＋`AGENTS.md` からの `@` 参照方式を見送り、直書きスリム化を採用**  
  `@path` 自動インポートは主に Claude Code 固有機能であり 4 ツール共通仕様ではないため、他ツールでガードレールが読まれないリスクがある。また自動展開される場合はコンテキスト消費量も減らない。直書きのまま 24 行へ圧縮することで 1 画面可読性と 4 ツール互換・トークン削減を両立できるため、直書き方式を採用した。
* **2026-12-03：設計フェーズ（`aico-ticket-design`）は独立実施せず実装フェーズ内で関連仕様書を同時更新**  
  新規アーキテクチャ設計ではなく既存規約・仕様記述のスリム化整合であるため、計画承認後に直接実装フェーズへ進み、`docs/03.spec/05.agent-config.md` と `docs/02.policy/06.agent-and-skills.md` を同時更新する。
