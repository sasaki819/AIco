# 作業計画

## 合意した仕様

### 1. `aico-write-markdown` の 2 層分離

配布原本の配置先は `template/management/templates/optional-skills/aico-write-markdown/` のみとし、`template/.agents/skills/aico-write-markdown/` は作成しない（単一退避原本原則を維持する）。  
旧 `template/management/templates/optional-skills/aico-write-markdown.md` は削除する。

| ファイル | 目安規模 | 収録内容 | 参照条件 |
| :--- | :--- | :--- | :--- |
| `SKILL.md` | 65〜75 行 | 目的・入力・前提条件・参照分岐手順・読みやすさ原則の要点・形式の規約（文体/要求レベル/改行・表・体言止め・記号）・AIco 技術要件・完了条件・報告形式 | 常時適用。テンプレート付き定型管理記録（議事録・ADR・チケット・Runbook・PR/MR 文面・定型報告）は本ファイルのみで完結し、`references/` は読まない |
| `references/writing-guide.md` | 90〜100 行 | 読みやすさ原則の詳説（段階的詳細化・認知負荷低減・スキャン性向上）と表現の手本（NG → OK 例 1・例 2） | テンプレートのない長文の新規執筆（システム設計書・仕様書・README・解説文書等）、または既存文書の推敲・リライト・可読性レビュー時のみ参照する |

### 2. ディレクトリ型オプショナルスキルの共通仕様

#### 原本解決ルール（単一 `.md` 共存と競合防止）

`_lib/agents_sync.py`・`doctor.py`・`installer/install.py`・`installer/upgrade.py` のすべてで、`optional-skills/` 配下をスキル `<name>` ごとに以下の 4 パターンで解決し、展開先相対パス辞書（`dict[str, Path]`）へ正規化する。

* `<name>.md` と `<name>/` が両方存在する場合：競合 `ERROR`（fail-closed）とし、旧ファイル残存を防止する。
* `<name>/` のみ存在する場合（ディレクトリ型）：`<name>/SKILL.md` を必須とし（欠損・非ファイルは `ERROR`）、`__pycache__` と `*.py[cod]` を除外して配下ファイルを再帰収集する。
* `<name>.md` のみ存在する場合（単一ファイル型）：`{"SKILL.md": <name>.md}` として扱い、既存 5 スキルと共存させる。
* 両方不在または不正種別の場合：`ERROR` とする。

#### 原本側の入力ガード

* リポジトリ外または破損シンボリックリンクを検出した場合は `ERROR` とする。
* 原本ディレクトリ配下に `scripts/` ディレクトリまたは禁止拡張子（`.py` / `.sh` / `.bat` / `.ps1`）が混入している場合は `ERROR` とする。
* 原本の読み込み（非 UTF-8・BOM・CRLF 等）で異常があっても、`diagnose_sync(..., collect_errors=True)` が途中停止せず `plan.errors` へ全件収集すること。

#### 再帰同期・オーバーレイ注入・削除（`_lib/agents_sync.py`）

* **有効時（`true`）**：原本マップの各ファイルを `.agents/skills/<name>/` へ再帰同期する。`SKILL.md` のみに `management/custom/skills/<name>.md` の `AICO:OVERRIDE` ブロックを注入し、`references/` 等の他ファイルは原本どおり同期する。
* **孤児ファイル・空サブディレクトリ掃除**：有効スキル配下の原本マップ外ファイルおよび期待ディレクトリ集合外の空サブディレクトリは、`.agents/`・`.claude/`・`.github/` すべてでドリフト検知・削除する。
* **無効時（`false`）**：`.agents/skills/<name>/`・`.claude/skills/<name>/`・`.github/skills/<name>/` をサブディレクトリごと再帰削除する（誤配置された同名ファイルや破損リンクも安全に除去する）。

#### 診断・導入・アップグレード（`doctor.py` / `installer/`）

* **`doctor.py`**：Category 2 の退避原本検査を単一 `.md`・ディレクトリ型両対応（`SKILL.md` 必須・両存 `ERROR`・禁止ファイル/リンク検査）へ拡張し、Category 4 の `diagnose_sync` 連携で展開先 `references/` の改ざん・欠損・孤児・空ディレクトリを検知する。
* **`installer/install.py`**：Step 2b でディレクトリ型オプショナルスキルを `.agents/skills/<name>/` 配下へ再帰展開する（standalone・stdlib-only 制約を維持し、競合時は `InstallError` で fail-closed）。
* **`installer/upgrade.py`**：事前収集で単一 `.md` とディレクトリ型の双方を解決・競合検査する。Step 2c の `_mirror_tree` により旧 `management/templates/optional-skills/aico-write-markdown.md` を自動削除して新版ディレクトリを配置し、Step 4 の新版 `sync_agents.py` で有効時展開（既存オーバーレイ再注入込み）・無効時維持を行う。

### 3. 関連仕様書・マニュアルの更新範囲

* **仕様書（`docs/03.spec/`）**：`05.agent-config.md`・`06.skills.md`・`07.scripts.md`・`08.adoption-and-migration.md` の単一 `.md` 前提記述と `aico-write-markdown` 構成記述を更新する。
* **マニュアル（`docs/04.user-guide/`・`template/management/01.manual/`）**：必要箇所の記述を整合させ、両ディレクトリの完全一致を維持する。

### 4. 対象外（スコープ外）

* ルート直下の運営領域（`management/`・`.agents/` 等）への直接改造（リリース前に `tools/aico.sh update --source .` で自己適用する）。
* スクリプト `--json` 出力のコンパクト化（別チケット `20261211-080653-ticket-compact-script-json-and-dedup-output` で本件マージ後に直列実施する）。
* バイナリ資産の同期対応（現時点のオプショナルスキルは UTF-8 テキスト資産のみとする）。

## ステップ一覧

* [x] 関連仕様書（`docs/03.spec/05, 06, 07, 08`）とマニュアル（`docs/04.user-guide/`・`template/management/01.manual/`）のディレクトリ型オプショナルスキルおよび `aico-write-markdown` 2 層構成の記述を更新する
* [x] `template/management/templates/optional-skills/aico-write-markdown/` に `SKILL.md`（65〜75 行）と `references/writing-guide.md`（90〜100 行）を作成し、旧 `aico-write-markdown.md` を削除する
* [x] `template/management/scripts/_lib/agents_sync.py` にディレクトリ型オプショナルスキルの原本解決・入力ガード・再帰同期・孤児ファイルおよび空サブディレクトリ掃除・`SKILL.md` 限定オーバーレイ注入を実装する
* [x] `template/management/scripts/doctor.py` の退避原本検査（Category 2）および同期診断連携をディレクトリ型オプショナルスキルへ対応させる
* [x] `installer/install.py` および `installer/upgrade.py` をディレクトリ型オプショナルスキルの展開・競合検査・旧 `.md` からのアップグレードへ対応させる
* [x] 既存テスト（`tests/test_user_guide.py`・`tests/test_daily_scripts.py`）を更新し、ユニット・日次同期・オーバーレイ・アップグレードの新規テストを `tests/test_lib.py`・`tests/test_daily_scripts.py`・`tests/test_lifecycle.py`・`tests/test_user_guide.py` へ追加する
* [x] `python3 -m unittest discover -s tests -v`（Linux）および Windows 11 検証 VM（`ssh win11`：管理者権限＋`gsudo -i Medium` 一般権限）で全件通過を確認する

## 検証方針

### 自動テスト観点

* **ユニット（`tests/test_lib.py`）**：単一 `.md` / ディレクトリ型混在解決、`.md` とディレクトリ両存エラー、`SKILL.md` 欠損エラー、原本側シンボリックリンク・禁止スクリプト・非 UTF-8 読み込み時の `diagnose_sync` エラー全件収集。
* **日次同期・診断（`tests/test_daily_scripts.py`）**：`install` / `init` での 3 ツール先（`.agents/`・`.claude/`・`.github/`）への再帰展開、`--disable-skills` / `--enable-skills` での再帰削除・再展開、`references/writing-guide.md` 改ざん・削除・CRLF/BOM 混入および孤児ファイル・空サブディレクトリの検知と復元、`SKILL.md` 限定オーバーレイ注入と可逆復帰、退避原本競合・欠損時の fail-closed。
* **アップグレード（`tests/test_lifecycle.py`）**：旧 `optional-skills/aico-write-markdown.md` 構成からの `update.py` 実行（有効時・オーバーレイ設定済み時・無効化済み時・`--dry-run` 非変更）で旧 `.md` 残存やエラーが起きないこと。
* **文書・整合性（`tests/test_user_guide.py`）**：`aico-write-markdown` の `SKILL.md` 行数目安・分岐条件・`references/writing-guide.md` リンク実在・UTF-8/LF、単一退避原本原則（コア 15＋オプショナル 6）、`docs/04.user-guide/` と `template/management/01.manual/` の完全一致。

### 対象環境

* **Linux（Ubuntu）**：`python3 -m unittest discover -s tests -v` を実行し、全件通過を確認する。
* **Windows 11 検証 VM（`ssh win11`・`C:\Users\sasaki\data\aico`）**：作業ブランチを転送して管理者権限および通常ユーザー権限（`gsudo -i Medium`）で `uv run -m unittest discover -s tests -v` を実行し、検証後に作業ツリーと一時ファイルをクリーンな状態へ戻す（既知のシンボリックリンク権限スキップがある場合は実測結果を記録する）。

## 判断ログ

* **テキスト資産限定でのミラー実装**：現行 `effective_skills: dict[str, str]` はテキスト前提であり、オプショナルスキルにバイナリ資産は存在しないため、UTF-8/LF テキスト資産を前提に再帰同期する方針とした（バイナリ対応は必要時に別途拡張する）。
* **`installer/` での独立解決ロジック**：`installer/install.py`・`installer/upgrade.py` は standalone（stdlib-only）制約により `_lib/` を import できないため、同一仕様の原本解決・競合判定ヘルパーを独立実装し、テストで両者の一致を担保する。
* **空サブディレクトリ掃除の追加**：ファイル単位の孤児削除だけでは空サブディレクトリ残存を見落とすため、期待ディレクトリ集合外の空ディレクトリも同期計画・診断で検知して掃除する。
