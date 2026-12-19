# 作業計画

## 合意した仕様

ADR（[20261204-215304-adr-skill-customization-and-optional-skills.md](../../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)）にもとづき、配布原本（`template/`・`installer/`・`docs/`・`tests/`）へ以下を実装する。

### 1. 規約・スキルの 3 段階優先順位と二重適用禁止

* `template/AGENTS.md`（基本原則）に、規約・スキルの優先順位（1. プロジェクト固有 ＞ 2. AIco 組み込み ＞ 3. 個人設定）と重複時の二重適用禁止、および `optional_skills` で `false` にしたスキルを使用しない原則を簡潔に明記する。
* 既存 10 スキル内の旧 `aico-markdown-write` 参照を、プロジェクト固有規約優先・未定義かつ有効時に `aico-write-markdown` を適用する表現へ統一する。

### 2. `aico-write-markdown` の改名と Vault 最新版反映

* スキル名を `aico-markdown-write` から `aico-write-markdown` へ変更する。
* 本文は Vault 最新 `public/it/ai/policy/AI向けMarkdown文書作成ルール.md`（`docs/01.tips/write-markdown.md` と同内容）をベースとし、AIco 固有の技術要件（UTF-8 BOM なし・LF 改行、H1 単一・見出しレベル飛び禁止、コードブロック言語識別子、Mermaid ラベル二重引用符、管理記録間の相対リンクと frontmatter 不変 ID）を統合する。
* 前提条件に「プロジェクト固有の Markdown 規約・スキルが定義されている場合はそちらを優先し本スキルを二重適用しない」旨を明記する。

### 3. `optional_skills` マニフェスト仕様と退避原本（単一原本化）

* 対象オプショナルスキルは以下 6 件とする。
  * `aico-write-markdown`
  * `aico-ticket-pr`
  * `aico-create-runbook`
  * `aico-runbook-run`
  * `aico-archive`
  * `aico-feedback`
* **単一原本配置**：`template/.agents/skills/` にはコア 15 スキルのみを配置し、オプショナル 6 スキルの原本は `template/management/templates/optional-skills/<skill-name>.md` のみに保持する（`SKILL.md` 以外のファイル名とし、AI ツールからの誤読と二重管理を防ぐ）。
* **マニフェスト（`schema_version: 1` 維持）**：`template/management/aico-manifest.json` に `optional_skills`（上記 6 スキルすべて `true`）を追加する。`manifest.py` では後方互換のため任意キー扱いとし、未記載キーは `true` とみなす（未知キー・非 bool 値は `ERROR`）。

### 4. 各スクリプト・インストーラの振る舞い

* **`installer/install.py`**：初回展開時に `template/management/templates/optional-skills/` の全 6 ファイルを導入先 `<management_root>/templates/optional-skills/` へコピーし、あわせて既定 `true` の 6 スキルを `.agents/skills/<skill-name>/SKILL.md` へ展開する。
* **`template/management/scripts/_lib/agents_sync.py` / `sync_agents.py`**：`only in ("all", "skills")` の同期計画で `optional_skills` を評価し、`true` のスキルは `<management_root>/templates/optional-skills/<name>.md` から `.agents/skills/<name>/SKILL.md` へ配置・最新化、`false` のスキルは `.agents/skills/<name>/` ごと削除したうえで `.claude/skills/`・`.github/skills/` へミラー同期する（`--dry-run` / `--check` 対応）。
* **`template/management/scripts/doctor.py`**：カテゴリ 2 で `optional_skills` の妥当性および退避原本の存在を検証し、カテゴリ 4 で `check_sync_drift()` を通じて無効スキルの残存・有効スキルの欠落・内容差分を検知する。
* **`template/management/scripts/init.py`**：
  * CLI オプションとして `--enable-skills <csv>` および `--disable-skills <csv>` を追加する（未知スキル名・両同時指定は `ERROR`、未指定スキルは既存値を維持し欠損キーは `true` を補完）。
  * 対話ウィザードには `worker_models` と同様のオプトイン質問（`オプショナルスキル（aico-write-markdown 等 6 件）の有効/無効を変更しますか? (y/N)`）を追加し、`y` の場合のみ 6 スキル個別の有効／無効を確認する。
* **`installer/upgrade.py`**：
  * Step 2b の `.agents/skills/aico-*` ミラー対象はコア 15 スキルのみとし、廃止スキル（旧 `aico-markdown-write` 等）を削除する（オプショナル 6 スキルは Step 2b で勝手に削除・復活させず、Step 2c の `templates/` 更新 → Step 4 の `sync_agents.py` に委ねる）。
  * Step 4 のマニフェスト更新時に、既存導入先マニフェストで `optional_skills` 自体または一部キーが欠損していれば既定値 `true` で自動補完して保存する（既存導入先で `false` に設定済みの値は保持）。
* **対象外**：
  * スキル別オーバーレイ自動注入機構（別チケット `20261204-220008-ticket-skill-project-override-overlay` で実施）。
  * ルート直下の運営領域（`management/`・`.agents/` 等）への自己適用およびバージョン番号更新（リリース Runbook で実施）。

## ステップ一覧

* [x] 1. 仕様書更新（`docs/03.spec/01.directory-and-naming.md`, `05.agent-config.md`, `06.skills.md`, `07.scripts.md`, `08.adoption-and-migration.md`）を `aico-ticket-design` で反映する
* [x] 2. `template/management/templates/optional-skills/` へオプショナル 6 スキル原本を配置・移動し、`aico-write-markdown.md` を Vault 最新版＋AIco 固有要件へ刷新する（旧 `template/.agents/skills/aico-markdown-write/` は削除）
* [x] 3. `template/AGENTS.md` およびコア／オプショナル全スキルの優先順位・`aico-write-markdown` 参照文言を更新する
* [x] 4. `template/management/aico-manifest.json` および `template/management/scripts/_lib/manifest.py` に `optional_skills` 定数・正規化・検証を実装する
* [x] 5. `template/management/scripts/_lib/agents_sync.py`・`init.py`・`doctor.py` に `optional_skills` の展開・削除・ドリフト検証・CLI／対話設定を実装する
* [x] 6. `installer/install.py`・`installer/upgrade.py` を単一原本配置・`optional_skills` 補完・設定維持・旧 `aico-markdown-write` 自動削除へ対応させる
* [x] 7. ユーザーガイド・Tips（`docs/04.user-guide/`, `template/management/01.manual/`, `docs/01.tips/ai-agent-tips.md`）を更新し、`04.user-guide` と `01.manual` の完全一致を確認する
* [x] 8. 単体・日次・ライフサイクルテスト（`tests/test_lib.py`, `tests/test_daily_scripts.py`, `tests/test_lifecycle.py`, `tests/test_user_guide.py`）を追加・更新し、全テスト通過および `doctor.py` を確認する

## 検証方針

* **自動テスト（Linux ローカル）**：`python3 -m unittest discover -s tests -v` で既存 40 件＋新規追加テストの全件通過を確認する。
  * マニフェスト単体テスト：`optional_skills` 欠損時の後方互換、`false` 指定、未知キー・非 bool 値の `ERROR` 検知。
  * 同期・診断テスト：`init --disable-skills` / `--enable-skills` のオフライン往復、`.agents/skills/`・`.claude/skills/`・`.github/skills/` への反映、手動改変・欠落・残存の `sync_agents --check` および `doctor.py` ドリフト検知。
  * ライフサイクル・アップグレードテスト：初回 `install.py` で既定 6 スキル展開、無効化後の `upgrade.py` で `false` 設定が維持され復活しないこと、旧版（`optional_skills` なし・`aico-markdown-write` あり）からのアップグレードで `optional_skills` 補完と旧スキル自動削除＋新スキル展開が行われること、`--dry-run` の非変更保証。
  * ガイド整合テスト：`docs/04.user-guide/` と `template/management/01.manual/` の完全一致およびリンク切れ 0 件。
* **整合性診断**：`uv run management/scripts/doctor.py` で `ERROR` 0 件を確認する。
* **未検証環境の明記**：Windows 検証環境（`ssh win11`）での実機確認は、必要時のみ追加実施とし、未実施の場合は DoD に明記する。

## 判断ログ

* **退避原本の単一原本化（2026-12-05）**：`template/.agents/skills/` と `template/management/templates/optional-skills/` の二重配置を避けるため、オプショナル 6 スキルは `templates/optional-skills/` を唯一の原本とし、`install.py` と `agents_sync.py` で `.agents/skills/` へ展開する方式を採用した。
* **後方互換マイグレーション方式（2026-12-05）**：`pr_template` の前例に合わせて `schema_version: 1` を維持し、版別マイグレーションスクリプトは新設せず `manifest.py` の既定値フォールバック＋`upgrade.py` / `init.py` での自動補完を採用した。
* **`init.py` の UI / CLI（2026-12-05）**：CLI は `--enable-skills` / `--disable-skills`（カンマ区切り）とし、対話ウィザードは初回導入の手間を増やさないよう `worker_models` と同じオプトイン質問とした。
