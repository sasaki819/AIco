# 作業計画

## 合意した仕様

### 1. Antigravity ワーカー定義の出力仕様

* **生成対象と配置**: [agents_sync.py](../../../../template/management/scripts/_lib/agents_sync.py) が生成する `.agents/agents/worker-{high,middle,low}.md`（`worker_models.antigravity` 使用時）について、既存の `name`・`description`・`model`（空文字時は省略、`effort` は引き続き非出力）に加え、以下を frontmatter へ固定出力する。
  * `subagent: true`
  * `mainAgent: false`
  * `tools`: `read_file`, `edit_file`, `write_file`, `run_command`, `manage_task`, `search_web`（[frontmatter.py](../../../../template/management/scripts/_lib/frontmatter.py) の YAML ブロック配列形式で出力）
* **出力キー順**: `name` → `description` → `model`（非空時のみ）→ `subagent` → `mainAgent` → `tools`。
* **根拠**: 正規 `agy`（1.5.20）の実機検証（[実機検証記録](notes/001-agy-subagent-verification.md)）により、`subagent` / `mainAgent` 省略時はメインエージェント一覧へ混入すること、および `tools` 省略時は読み取り専用（`edit_file`・`write_file`・`run_command` なし）へ制限されることを確認した。

### 2. 外部 ACP / ローカルハーネス制約時のフォールバック原則

* **設計仕様（[05.agent-config.md](../../../../docs/03.spec/05.agent-config.md)・[06.skills.md](../../../../docs/03.spec/06.skills.md)・[06.agent-and-skills.md](../../../../docs/02.policy/06.agent-and-skills.md)）**:
  * **カスタムワーカー未読込時**: 外部 ACP / ローカルハーネス等が `.agents/agents/worker-*` を認識しない場合でも、親セッションの自己追認で代用せず、その環境で利用可能な独立コンテキストのサブエージェント（例：`research` / `self` 等）へ 5 項目委譲規約を満たして代替委譲する。
  * **ティア／モデル解決不可時**: `pro` / `flash` / `flash_lite` 等のティア指定がプラットフォーム未接続等で解決できない場合は、実行を止めず `inherit`（親セッション相当）へフォールバックする。
  * **権限／サンドボックス／サブエージェント不在時**: サブエージェント内の特定操作（コマンド実行等）や独立コンテキスト機能が環境制約により利用できない場合は、独立コンテキストで検証できた範囲と実行できなかった検証・制約理由を切り分け、レビュー実施記録（`実行環境`・`未確認事項`）や報告欄へ事実を明記して親セッションまたは人間確認へ引き継ぐ。
* **必須委譲スキルへの最小限の追記**: 独立コンテキスト委譲を必須とする配布テンプレート [aico-review](../../../../template/.agents/skills/aico-review/SKILL.md) および [aico-review-recheck](../../../../template/.agents/skills/aico-review-recheck/SKILL.md) へ、外部 ACP / ローカルハーネス等で `worker-*` やティア解決が利用できない場合のフォールバック注記（1 文）を追加し、`05.agent-config.md` と矛盾しない運用導線を確保する。
* **ユーザーガイドおよび配布マニュアル（[05.worker-models.md](../../../../docs/04.user-guide/05.worker-models.md)・[配布版 05.worker-models.md](../../../../template/management/01.manual/05.worker-models.md)）**:
  * Antigravity の `.agents/agents/worker-{high,middle,low}.md` は正規 Antigravity（`agy` CLI / Desktop）向け定義であること、および外部 ACP ハーネス（例：Happier 経由の `agy_acp_server`）ではカスタムワーカー未読込・ティア未対応のため `inherit` やビルトインの独立サブエージェントへフォールバックする旨の補足注記を追記し、両ファイルをバイト一致させる。

### 3. 対象外・制約事項

* **運営領域の非改変**: ルート直下の `AGENTS.md`、`.agents/`、`management/01.manual/` 等は手作業で編集しない（自己適用はリリース前手順の責務）。
* **`template/AGENTS.md` の非変更**: コンテキスト肥大化防止のため、`template/AGENTS.md` へはハーネス別の条件分岐やフォールバック手順を持ち込まない。
* **インストール／アップグレード導線**: [installer/](../../../../installer/install.py) はワーカー定義を直接生成せず配布後の `sync_agents.py` に委譲しているため変更対象外とする。既存の配布導入先では次回アップデート／`sync_agents.py` 実行時に新形式へ追従する。

## ステップ一覧

* [x] **Step 1（設計仕様・方針）**: [05.agent-config.md](../../../../docs/03.spec/05.agent-config.md)（Antigravity frontmatter 出力仕様表・ハーネス制約表記・4.4 節フォールバック原則）、[06.skills.md](../../../../docs/03.spec/06.skills.md)（1.5 節・`aico-review` / `aico-review-recheck` 補足）、[06.agent-and-skills.md](../../../../docs/02.policy/06.agent-and-skills.md)（ハーネス差異・フォールバック方針）を更新する。
* [x] **Step 2（配布スクリプト実装）**: [agents_sync.py](../../../../template/management/scripts/_lib/agents_sync.py) を更新し、`tool == "antigravity"` 時に `subagent: true`、`mainAgent: false`、`tools: ["read_file", "edit_file", "write_file", "run_command", "manage_task", "search_web"]` を出力する（Claude / Codex / Copilot の出力および `model == ""` 時の省略ルールは維持）。
* [x] **Step 3（配布スキル・ガイド・マニュアル更新）**: [aico-review](../../../../template/.agents/skills/aico-review/SKILL.md) と [aico-review-recheck](../../../../template/.agents/skills/aico-review-recheck/SKILL.md) にフォールバック注記を追加し、[05.worker-models.md](../../../../docs/04.user-guide/05.worker-models.md) と [配布版 05.worker-models.md](../../../../template/management/01.manual/05.worker-models.md) を同一内容で更新する。
* [x] **Step 4（自動テスト更新）**: [test_lib.py](../../../../tests/test_lib.py) と [test_lifecycle.py](../../../../tests/test_lifecycle.py)（および必要に応じて [test_daily_scripts.py](../../../../tests/test_daily_scripts.py)）を更新し、Antigravity ワーカーの `subagent: true`・`mainAgent: false`・`tools`（YAML ブロック配列含む）・`effort` 非出力・`model` 空文字時安全省略・`sync_agents` べき等性を検証するテストを追加する。
* [x] **Step 5（全体検証・整合確認）**: `python3 -m unittest discover -s tests -v`、`tools/aico.sh doctor --strict`、一時ディレクトリでの `sync_agents.py` 実生成＋`agy --add-dir` 認識確認、および `git diff --stat` による対象外（ルート運営領域）未改変を確認する。

## 検証方針

* **自動テスト**: `python3 -m unittest discover -s tests -v`（既存の全テスト＋Antigravity 互換性・ユーザーガイド同期・ライフサイクル検証がすべて通過すること）。
* **整合診断**: `tools/aico.sh doctor --strict`（`ERROR=0`, `WARN=0`）。
* **実環境・生成物照合**:
  * 一時導入リポジトリ上で `sync_agents.py` が生成した `.agents/agents/worker-{high,middle,low}.md` を `agy --add-dir <tmpdir> agents` へ渡し、メインエージェント一覧に混入せず、かつ `Available subagents` と `invoke_subagent` で `tools` が有効化されること（`--dry-run` / 本番生成後のべき等性含む）。
  * `docs/04.user-guide/05.worker-models.md` と `template/management/01.manual/05.worker-models.md` がバイト一致していること（`test_user_guide.py` にて検証）。
  * 未確認事項として残る Antigravity Desktop GUI 上の表示挙動は実機環境差として明記し、CLI（`agy` 1.5.20）で確認した範囲と区別する。

## 判断ログ

* **2026-12-04（`tools` リストの選定）**: 正規 `agy`（1.5.20）で CLI 名 6 種（`[read_file, edit_file, write_file, run_command, manage_task, search_web]`）と IDE 名 7 種（`[view_file, write_to_file, replace_file_content, list_dir, grep_search, find_by_name, run_command]`）を比較検証した。後者でも CLI 名へ正規化されるが `search_web` が付与されず、`list_dir`/`grep_search`/`find_by_name` も増加しなかったため、`agy` 組み込みガイド推奨かつ実機で 6 ツールすべて有効化された CLI 名 6 種を採用する。
* **2026-12-04（3 段階ワーカーの権限統一）**: `worker-low` でも `doctor` や修正作業でコマンド実行（`run_command`）やファイル更新が必要になり得るため、3 段階すべてに同一 `tools` セットを持たせ、読み取り専用か編集可かは親セッションの 5 項目委譲プロンプト（変更可否）で制御する設計とした。
* **2026-12-04（YAML ブロック配列 vs インライン配列）**: [frontmatter.py](../../../../template/management/scripts/_lib/frontmatter.py) の `dump_frontmatter` は `list[str]` を YAML ブロック配列で出力する。正規 `agy`（1.5.20）実機でブロック配列がインライン配列と完全に同一認識・ツール付与されることを確認したため、既存シリアライザを変更せず `dump_frontmatter` 標準形式で出力する。
* **2026-12-04（フォールバック記載箇所）**: `template/AGENTS.md` のコンパクト化方針（[20261203-225030-ticket-compact-agents-md](../20261203-225030-ticket-compact-agents-md/index.md)）を維持するため `template/AGENTS.md` には追記せず、設計仕様（`05.agent-config.md` / `06.skills.md`）、方針（`06.agent-and-skills.md`）、利用者ガイド（`05.worker-models.md`）、および必須委譲スキル（`aico-review` / `aico-review-recheck`）の 1 文注記に限定して配置する。
* **2026-12-04（ADR の要否判断）**: Antigravity ワーカーの frontmatter 項目（`subagent` / `mainAgent` / `tools`）および外部ハーネス制約時のフォールバック原則は、`aico-manifest.json` の共通スキーマ（`model` / `effort`）を変更せず、既存仕様章（`05.agent-config.md`・`06.skills.md`）と方針章（`06.agent-and-skills.md`）の追記で完結する。判断経緯も元議事録 [20261204-015540-discussion-antigravity-subagent-compat](../../../02.discussions/20261204-015540-discussion-antigravity-subagent-compat.md) および本ログへ記録済みのため、独立 ADR の新規作成は不要と判断した。
