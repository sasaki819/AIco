# 作業計画

## 合意した仕様

ADR（[20261204-215304-adr-skill-customization-and-optional-skills.md](../../../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)）にもとづき、配布原本（`template/`・`installer/`・`docs/`・`tests/`）へスキル別プロジェクト固有オーバーレイ自動注入機構を実装する。

### 1. オーバーレイ配置・注入位置・可逆フォーマットと入力ガード

* **配置場所**：導入先リポジトリの `<management_root>/custom/skills/<skill-name>.md`（プロジェクト固有資産、`upgrade.py` の保護対象）。
* **注入位置と厳密な可逆フォーマット**：対応する `.agents/skills/<skill-name>/SKILL.md` の末尾へ、原本末尾の余分な空行を除いて単一 `\n` に整えた後、以下の形式で追記する（余計な見出しは自動挿入しない）。
  ```markdown
  <base>

  <!-- AICO:OVERRIDE:BEGIN -->

  <override_body_lf_trimmed>

  <!-- AICO:OVERRIDE:END -->
  ```
* **未存在・削除・空白のみ時の振る舞い**：オーバーレイが存在しないスキルにはマーカーを付与しない。オーバーレイが削除された（または空または空白のみになった）場合は、次回 `sync_agents.py` 実行時に `<!-- AICO:OVERRIDE:BEGIN -->` 〜 `<!-- AICO:OVERRIDE:END -->` と直前の区切り空行を除去して単一 `\n` 終端へ戻す（原本とバイト完全一致）。
* **入力ガード（fail-closed、`custom/skills/*.md` 全件へ対象スキル判定より先に適用）**：リポジトリ外または破損シンボリックリンク（`resolve().relative_to(repo_root.resolve())` で検証）・UTF-8 BOM（`\ufeff`）混入・CR / CRLF 改行・コードフェンス内外問わず行頭空白除去後の `<!-- AICO:` 行混入・`SKILL.md` 内 `AICO:OVERRIDE` マーカー破損（終了行以降の非空白テキスト混入含む、有効オプショナルスキルの既存 `SKILL.md` も対象）は `ERROR` として拒否する。本文トリムは先頭・末尾の空行／空白のみ行を除去し、行内インデントと行末スペースは保持して `<!-- AICO:OVERRIDE:END -->\n` で終端する。

### 2. 対象スキル範囲と判定レベル

* **対象スキル**：AIco が提供する `aico-*` スキル（コア 15 スキルおよび `optional_skills` で有効なオプショナルスキル）に限定する。
* **`WARN`**（`sync_agents.py` はスキップ＋警告、`doctor.py` は `WARN`）：
  * 存在しないスキル名・廃止済みスキル名・非 `aico-*` 名向けのオーバーレイファイル配置
  * `optional_skills` で `false`（無効化済み）のスキル向けオーバーレイファイル配置
  * `custom/skills/` 直下のサブディレクトリおよび `.gitkeep` 以外の非 `.md` ファイル（`.gitkeep` は無視）
  * 空または空白のみのオーバーレイファイル
  * コードフェンス外の本文行における `# H1` 行（注入先 `SKILL.md` の H1 重複防止）
* **`ERROR`**：
  * オーバーレイ未反映・削除未反映・ミラー先（`.claude/skills/`・`.github/skills/`）との未同期ドリフト
  * `.agents/skills/*/SKILL.md` における `AICO:OVERRIDE` マーカー破損（開始／終了欠落・重複・順序不正等）。`doctor.py` では全スキルを個別検証し、1 件目の破損で後続エラーを隠蔽しない
  * オーバーレイ本文内への `<!-- AICO:` 禁止マーカー混入、UTF-8／LF 違反、リポジトリ外または破損シンボリックリンク
* **`doctor.py` の既存構造調整**：`<management_root>/custom/skills/` 配下は **`resolve()` 前の論理パス**で Category 6（UTF-8/LF 検査）および Category 7（管理記録向け H1 必須・リンク検証）の対象外とし、`custom/skills/` 検証は Category 4 へ一元化する（シンボリックリンク経由の除外すり抜け・二重報告を防止）。Category 4 は一部オーバーレイの入力ガード違反や一部 `SKILL.md` のマーカー破損があっても後続ファイルやワーカー・`CLAUDE.md`・他スキル同期検証を中断せず全件収集する（`SKILL.md` の `AICO:OVERRIDE` 破損報告自体は Category 5 へ集約）。あわせて Category 4 の `sync_warns` 改善案内を警告内容に応じて適切に提示する。

### 3. 各スクリプト・インストーラ・`AGENTS.md` の振る舞い

* **`template/management/scripts/_lib/markers.py`**：既存の 2 種マーカー前提分岐を 3 種（`managed` / `auto` / `override`）へ一般化し、`upsert_override_block`・`remove_override_block`・禁止マーカー検査関数を追加する。
* **`template/management/scripts/_lib/agents_sync.py` / `sync_agents.py`**：オプショナルスキル展開とオーバーレイ注入・除去を 1 パス統合（「ベース確定 → オーバーレイ適用／除去 → ディスク上の `.agents/skills/<name>/SKILL.md` と 1 回比較して `plan.writes` 登録・`effective_skills` 更新 → `.claude/skills/`・`.github/skills/` へミラー」）し、二重書き込みや `--dry-run` / `--check` 時の誤差分を防ぐ。
* **`installer/upgrade.py`**：Step 2c は `("01.manual", "templates", "scripts")` のみミラーするため `<management_root>/custom/skills/` は保護される。Step 2b のコアスキル `SKILL.md` 比較時は、導入先既存 `SKILL.md` から既存 `AICO:OVERRIDE` ブロックを除いたベース部と新テンプレート原本を UTF-8（BOM なし）・LF の生バイト一致で比較し、ベースまたは改行／BOM に差異がある場合のみ差し替えて Step 4 の `sync_agents.py` でオーバーレイを再注入する（既存 `AICO:OVERRIDE` 破損時は fail-closed 停止、非 `SKILL.md` 補助ファイルは従来どおりミラー差し替え）。
* **`template/AGENTS.md`**：AIco 由来領域保護および 3 段階優先順位の箇条書きへ、スキル別オーバーレイ（`management/custom/skills/<skill-name>.md`）の位置づけを簡潔に追記する（行数は増やさない）。

### 4. ドキュメント整備と対象外

* **仕様書**：`docs/03.spec/` の 5 ファイル（`01.directory-and-naming.md`, `05.agent-config.md`, `06.skills.md`, `07.scripts.md`, `08.adoption-and-migration.md`）を更新する。
* **ユーザーガイド・マニュアル**：`docs/04.user-guide/` および完全同期先 `template/management/01.manual/`（`03.cheatsheet.md`, `04.user-guide.md`）に、オーバーレイの使い方と記述例 3 種（GitHub Issues 連携・ADR 基準・レビュー時のワーカー段階変更／独自サブエージェント委譲）を整備する。
* **対象外**：ルート直下の運営領域（`management/`・`.agents/`・`.claude/` 等）への自己適用およびバージョン番号更新（`0.2.2` 維持）は対象外とし、リリース Runbook で実施する。

## ステップ一覧

* [x] 1. 仕様書 5 ファイル（`docs/03.spec/01.directory-and-naming.md`, `05.agent-config.md`, `06.skills.md`, `07.scripts.md`, `08.adoption-and-migration.md`）を `aico-ticket-design` で更新する
* [x] 2. `template/management/scripts/_lib/markers.py` に `AICO:OVERRIDE` マーカー 3 種一般化・`upsert_override_block`・`remove_override_block`・禁止マーカー検査を実装する
* [x] 3. `template/management/scripts/_lib/agents_sync.py`（および `sync_agents.py`）にオーバーレイ読込・1 パス注入／クリーン除去・入力ガード・警告・`--dry-run` / `--check` 対応を実装する
* [x] 4. `template/management/scripts/doctor.py` にオーバーレイ検証（全スキル個別マーカー検証・`custom/skills/` 検証・Category 6・7 除外（`resolve()` 前論理パス）・Category 4 非中断検証および改善案内改善）を実装する
* [x] 5. `installer/upgrade.py` の Step 2b コアスキル比較を `AICO:OVERRIDE` 除去後ベース比較へ対応させ、`<management_root>/custom/skills/` 保護とアップグレード後再注入を保証する
* [x] 6. `template/AGENTS.md`・`docs/04.user-guide/`・`template/management/01.manual/`（`03.cheatsheet.md`, `04.user-guide.md`）を更新し、記述例 3 種整備と `04.user-guide` / `01.manual` の完全一致を確認する
* [x] 7. 単体・結合・アップグレード・ガイドテスト（`tests/test_lib.py`, `tests/test_daily_scripts.py`, `tests/test_lifecycle.py`, `tests/test_user_guide.py`）を追加・更新し、全テスト通過および `doctor.py` の `ERROR=0` を確認する

## 検証方針

* **自動テスト（Linux ローカル）**：`python3 -m unittest discover -s tests -v` で既存 46 件＋新規追加テストの全件通過を確認する。
  * マーカー単体テスト（`tests/test_lib.py`）：`upsert_override_block` / `remove_override_block` の厳密な可逆性・べき等性・マーカー破損検出・禁止マーカー混入検出。
  * 同期・診断結合テスト（`tests/test_daily_scripts.py`）：コア／オプショナル双方へのオーバーレイ注入と `.claude/skills/`・`.github/skills/` ミラー、削除時のクリーン除去、`--dry-run` / `--check`、未同期ドリフト・マーカー破損・無効化／未知スキル名・空白のみ・`# H1` 行・UTF-8 BOM／CRLF・禁止マーカー・外部シンボリックリンクに対する `sync_agents.py` と `doctor.py` の挙動。
  * アップグレードテスト（`tests/test_lifecycle.py`）：`<management_root>/custom/skills/` の保護、無変更コアスキルに対する `--dry-run` 含む誤差分なし、ベース変更を伴うアップグレード後のオーバーレイ再注入と設定維持。
  * ガイド整合テスト（`tests/test_user_guide.py`）：`docs/04.user-guide/` と `template/management/01.manual/` の完全一致・リンク切れ 0 件・禁止語検査。
* **整合性診断**：`uv run management/scripts/doctor.py --json` で `ERROR=0` を確認する。
* **未検証環境の明記**：Windows 検証環境での実機確認は、必要時のみ追加実施とし、未実施の場合は DoD に明記する。

## 判断ログ

* **注入位置と厳密な可逆フォーマット（2026-12-05）**：配布原本の全 21 スキルが単一 `\n` 終端かつ `<!-- AICO:` 未含有であることを確認したうえで、余計な見出しを自動挿入せず末尾へ `AICO:OVERRIDE` ブロックを追記し、削除時は原本とバイト完全一致へ復元する方式を採用した。
* **未知／廃止／無効化スキル向けオーバーレイの判定レベル（2026-12-05）**：将来の AIco アップグレードでスキル廃止が起きた際に `upgrade.py` Step 5 の `doctor.py` が不要に失敗するのを防ぐため、`ERROR` ではなく `WARN`（同期時はスキップ＋警告）とする設計を採用した。
* **1 パス統合同期と `upgrade.py` Step 2b ベース比較（2026-12-05）**：オプショナルスキルとオーバーレイを `agents_sync.py` 内で 1 パス統合して二重書き込みを防ぎ、`upgrade.py` Step 2b では既存 `AICO:OVERRIDE` ブロック除去後のベース部で新原本と比較することで、オーバーレイ運用時の無変更コアスキル誤差分を防止する方針とした。
