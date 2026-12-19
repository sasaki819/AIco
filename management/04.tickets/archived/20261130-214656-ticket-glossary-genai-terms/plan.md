# 作業計画

## 合意した仕様

### 1. 用語定義の追加・統制（`docs/02.policy/02.glossary-and-overview.md`）

AIco の文書・運用で用いられる生成 AI 関連用語について、ツール・ベンダーや個人ごとの呼称・定義の揺れを防ぐため、[docs/02.policy/02.glossary-and-overview.md](../../../../docs/02.policy/02.glossary-and-overview.md) を以下の章立てへ拡充する。  
ポリシー層の粒度制約（具体的なキー名・モデル名・ツール固有パスの詳細を持ち込まない）および常体・Markdown 品質規約を厳守する。

* **概要**：冒頭箇条書きへ生成 AI 関連の基本用語を含む旨を反映する。
* **1. 文書と資材の3層構造**（既存維持）
* **2. 仕事の流れと4種の管理情報**（既存維持）
* **3. 基本用語（プロセス・意思決定）**（既存維持：DoR・AC・DoD・ADR）
* **4. 生成AI関連の基本用語（実行基盤・構成要素）**（新設・11 語）：
  * AIツール、モデル、実行ハーネス（ハーネス）、コンテキスト、セッション、独立コンテキスト、コンテキストファイル、スキル、サブエージェント／ワーカー、推論強度、ユーザーレベル設定
* **5. 用語の統制（類似語の使い分け）**（旧 4 章を 2 区分へ整理）：
  * `5.1. プロセス・管理情報・ブランチ`（既存 6 語を維持）
  * `5.2. 生成AI・ツール機能`（新設・9 語：コンテキストファイル、実行ハーネス、AIツール、スキル、サブエージェント／ワーカー、条件付きの指示ルール、事前プロンプト、ワークフロー、メモリ）

### 2. 既存文書との整合

* [docs/03.spec/05.agent-config.md](../../../../docs/03.spec/05.agent-config.md) 内の軽微な表記揺れ（`条件付き指示ルール` → `条件付きの指示ルール`）をポリシーの採用語へ統一する。
* その他 `docs/02.policy/`・`docs/03.spec/`・`docs/04.user-guide/` 全体との矛盾がないことを確認する。

### 3. `v0.2.1` パッチバージョンアップリリース手順（2 段構成）

[docs/03.spec/08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md)（4.2 節）の 4 段階および `update.py` の事前ガードに従い、以下の 2 段構成で実施する。

1. **作業ブランチ（`feature/20261130-214656-ticket-glossary-genai-terms`）：用語定義追加とリリース準備（段階 2 相当）**
   * `docs/02.policy/02.glossary-and-overview.md` および `docs/03.spec/05.agent-config.md` を更新する。
   * 配布原本 3 箇所（`template/management/aico-manifest.json` の `aico_version`、`installer/install.py`・`installer/upgrade.py` の `AICO_VERSION`）を `"0.2.1"` へ更新する。
   * `installer/migrations/README.md` の時点記載を `v0.2.1` 時点の実態（既存記録・設定スキーマに影響しない PATCH 更新のためマイグレーションスクリプト不要）へ更新する。
   * `CHANGELOG.md` へ `## [v0.2.1] - <リリース日>` エントリを追記する（変更内容・変更意図・移行要否と手順・検証済み／未確認環境。`v0.2.0` 以降の全変更：生成 AI 用語定義追加、`05.worker-models.md` 最終確認日更新、`review-worker-models` Runbook 追加と本体設定同期を含む）。
   * Linux および Windows 11 VM（`core.autocrlf=true`・フレッシュクローン検証、管理者権限＋`gsudo -i Medium` 一般権限）で全自動テスト通過を確認し、独立コンテキストレビュー（`aico-review`）および必要時の修正・再確認を完了する（作業ブランチ上ではルート運営領域を手作業で改造しない）。
   * 作業ブランチ上で `uv run management/scripts/update_changed_files.py --ticket 20261130-214656-ticket-glossary-genai-terms` を実行して `index.md` の `## 変更ファイル` を反映・コミットしたうえで `main` へマージする。
2. **統合ブランチ（`main`）：自己適用検証・タグ発行・`latest` 更新・公開確認・クローズ（段階 3〜4 相当）**
   * `main` 上で `tools/aico.sh update --source .` を実行し、AIco 本体運営領域を `0.2.0` → `0.2.1` へ移行する（`management/01.manual/05.worker-models.md`・`aico_version: "0.2.1"` 反映）。
   * `tools/aico.sh doctor --strict`（`OK=9 / WARN=0 / ERROR=0`）および Linux・Windows 11 VM（`core.autocrlf=true`・フレッシュクローン検証、管理者権限＋`gsudo -i Medium` 一般権限）での全自動テスト通過を確認する。タグ発行前に実測結果（テスト件数・`doctor --strict`・ランタイム版数・検証範囲・リリース日）が `CHANGELOG.md` の記載と完全一致していることを照合し、不一致がある場合はタグ発行を行わず自己適用差分をロールバックして原因調査または `CHANGELOG.md` を見直したうえで再検証する。一致確認後に自己適用差分を `main` へコミットする。
   * 自己適用コミットに注釈付きタグ `v0.2.1`（`git tag -a v0.2.1 -m "Release v0.2.1"`）を発行し、同一コミットを指す fast-forward 専用ブランチ `latest`（同名タグなし）を更新して `origin`（GitLab）へ `main`・`latest`・`v0.2.1` を push する。
   * `git ls-remote` で開発元（GitLab）および公開ミラー（GitHub）の双方に同一コミットの `refs/tags/v0.2.1`・`refs/heads/latest` が反映されたことを確認する。
   * 全 6 AC の実物確認完了後、チケットを `done` へ確定して一覧・ダッシュボードを再生成する（`main` 上では `update_changed_files.py` を再実行しない）。

### 4. 対象外・制約

* 作業ブランチ内でルート運営領域（`management/01.manual/`・`management/scripts/`・`.agents/`・ルート `AGENTS.md` 等）を手作業で改造しない。
* `latest` ブランチと同名のタグは作成しない。
* `git commit`・`git push`・`git tag`・`latest` 更新は節目ごとに人間承認を得てから実施する。

## ステップ一覧

* [x] ステップ 1：`docs/02.policy/02.glossary-and-overview.md` に「4. 生成AI関連の基本用語（実行基盤・構成要素）」（11 語）および「5.2. 生成AI・ツール機能」（9 語）を追加し、`docs/03.spec/05.agent-config.md` の軽微な表記揺れを統一する。
* [x] ステップ 2：配布原本 3 箇所（`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py`）のバージョンを `0.2.1` へ更新し、`installer/migrations/README.md` を `v0.2.1` 時点の実態へ更新する。
* [x] ステップ 3：`CHANGELOG.md` へ `v0.2.1` エントリ（変更内容・変更意図・移行要否と手順・検証済み／未確認環境）を追記する。
* [x] ステップ 4：作業ブランチ上で Linux および Windows 11 VM（`core.autocrlf=true`・フレッシュクローン検証、管理者権限＋`gsudo -i Medium` 一般権限）の自動テスト全件通過と `tools/aico.sh doctor --strict` を確認し、独立レビュー（`aico-review`）を実施して指摘があれば解消する。
* [x] ステップ 5：作業ブランチ上で変更をコミット後、`update_changed_files.py` で `index.md` の `## 変更ファイル` を反映・コミットして `main` へマージする。その後 `main` 上で `tools/aico.sh update --source .` を実行し、`tools/aico.sh doctor --strict`・Linux／Windows 11 VM（`core.autocrlf=true`・フレッシュクローン検証）自動テスト全件通過を確認する。実測結果（テスト件数・`doctor --strict`・ランタイム版数・検証範囲・リリース日）が `CHANGELOG.md` と不一致の場合はタグ発行せずロールバックして原因調査または `CHANGELOG.md` を見直し、完全一致を確認したうえで自己適用差分をコミットする。
* [x] ステップ 6：自己適用コミットへ注釈付きタグ `v0.2.1` を発行し、`latest` ブランチを fast-forward 更新して `origin` へ push し、GitHub 公開ミラーへの反映を確認する。
* [x] ステップ 7：全 6 AC・DoD を実物照合してチケットをクローズし、一覧・ダッシュボードを再生成して `main` へ反映・push する。

## 検証方針

* **作業ブランチ検証（段階 2）**：
  * `docs/02.policy/02.glossary-and-overview.md` のポリシー粒度制約・Markdown 品質規約・既存文書との整合を目視およびスクリプトで確認する。
  * Linux：`uv run -m unittest discover -s tests -v` 全件通過、`tools/aico.sh doctor --strict` `OK=9 / WARN=0 / ERROR=0`。
  * Windows 11 VM（`ssh win11`、PowerShell / `core.autocrlf=true`・フレッシュクローン検証）：管理者権限で全件 `ok`、`gsudo -i Medium` 一般権限（開発者モード OFF）でシンボリックリンク境界検査 2 件のみ明示 `skipped`・他全件 `ok`。
  * 独立コンテキストレビュー（`aico-review`）を実施し、採用指摘があれば修正・独立再確認まで完了する。
* **統合ブランチ自己適用後検証（段階 3）**：
  * `tools/aico.sh update --source .` が例外フラグなしで終了コード `0`・エラー／警告 0 件で完了すること。
  * `tools/aico.sh doctor --strict` が `OK=9 / WARN=0 / ERROR=0` で通過すること。
  * Linux および Windows 11 VM（`core.autocrlf=true`・フレッシュクローン検証、管理者権限＋`gsudo -i Medium` 一般権限）で全自動テストが通過すること。
  * 実測結果（テスト件数・`doctor --strict`・ランタイム版数・検証範囲・リリース日）が `CHANGELOG.md` の記載と完全一致していることを照合し、不一致があればタグ発行せずロールバックして原因または `CHANGELOG.md` を見直すこと。
* **公開確認（段階 4）**：
  * `git ls-remote` で開発元（GitLab `origin`）および公開ミラー（GitHub `https://github.com/sasaki819/AIco.git`）の双方に同一コミットの `refs/tags/v0.2.1` と `refs/heads/latest` が存在することを確認する。

## 判断ログ

* **2026-11-30（対象バージョンの確定）**：`v0.2.0` 以降の変更は文書・運用更新中心であり既存記録・設定スキーマへ影響しないため、`v0.2.1`（PATCH）としてリリースする方針で合意した。
* **2026-12-01（対象語彙と章立ての確定）**：業界横断リサーチと AIco 既存文書照合に基づき、優先度「高＋中」の語彙（新設 4 章 11 語・5.2 節 9 語）を採択し、ポリシー層の粒度制約（具体キー名・モデル名・ツール固有パスを持ち込まない）を保つ方針で合意した。
* **2026-12-01（検証環境と次フェーズの確定）**：`v0.2.1` リリース品質を前回 `v0.2.0` と同等に担保するため、Linux 実機に加えて Windows 11 VM 実機（`core.autocrlf=true`・フレッシュクローン検証、管理者権限＋`gsudo -i Medium` 一般権限）でも自動テストを検証する方針で合意した。また新規設計書は不要なため `design` フェーズを省略し、`implementation / working` へ進む方針で合意した。
