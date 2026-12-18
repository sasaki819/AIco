# Changelog

AIco のバージョン履歴を記録する。バージョニングはセマンティックバージョニング（`MAJOR.MINOR.PATCH`、Git タグ `vMAJOR.MINOR.PATCH`）に従う。

## [v0.5.1] - 2026-12-19

### 変更内容

* **導入先ルート `.gitattributes` の AIco マーカー管理（`template/.gitattributes`・`installer/install.py`・`installer/upgrade.py`）**
  * 配布原本 `template/.gitattributes`（UTF-8 BOM なし・LF）を新設し、`# AICO:BEGIN`〜`# AICO:END` ブロック内にルート直下限定の `/tools/aico text eol=lf` および `/tools/aico.bat text eol=crlf` を定義した。
  * `installer/install.py` に未存在時新規作成・既存（マーカーなし）時マーカー外保持＆末尾追記・既存 `# AICO:BEGIN` 存在時エラー・`meta["gitattributes_mode"]` 記録を追加した。
  * `installer/upgrade.py`（Step 2e）に未存在時新規作成・既存（マーカーなし）時末尾追記・正常マーカーあり時ブロック内のみ置換（差分なし時スキップ・`--dry-run` 時非変更）を追加し、双方とも配布元および導入先 `.gitattributes` のシンボリックリンク・非ファイル衝突・UTF-8 BOM・非 UTF-8・破損マーカーに対して書き込み前 fail-closed ガードを実装した。
* **実行 OS・`core.autocrlf` 非依存のラッパー改行コード・`.gitattributes` 一律診断（`doctor.py`）**
  * `_lib/markers.py` に `# AICO:BEGIN` / `# AICO:END` 検証を追加し、`doctor.py` Category 5 でルート `.gitattributes` のマーカー整合（未存在・マーカー 0 件の独自設定は許容）を検査するようにした。
  * `doctor.py` Category 3 にルート `.gitattributes` の種別／UTF-8（BOM なし）検査（`ERROR`）、`tools/aico` 実体の CR/CRLF・UTF-8 BOM 検知（`ERROR`、UTF-8/LF 変換＋`git add --renormalize`・Windows `tools\aico.bat update` 優先案内）、`tools/aico.bat` 実体の単独 LF・UTF-8 BOM 検知（`WARN`）、`git check-attr -z text eol` による実効属性・`text=unset`（`binary`/`-text` 上書きや上位優先属性ファイル確認案内含む）検知（`WARN`）、および `git ls-files --eol` による追跡済み `tools/aico` の `i/crlf`・`i/mixed` 検知（`WARN`）を追加した。
* **仕様書・ガイド・自動テストの更新**
  * `template/AGENTS.md`（保護対象列挙へ `.gitattributes` マーカー内を追記し 30 行維持）、`docs/03.spec/{01,07,08}.md`、`docs/04.user-guide/{01,04}.md` および完全一致同期先の `template/management/01.manual/` を更新した。
  * `tests/`（`test_lib.py`・`test_user_guide.py`・`test_daily_scripts.py`・`test_lifecycle.py`）に `.gitattributes` ライフサイクル・fail-closed ガード・`doctor` EOL／属性／マーカー検査を追加し、自動テストを 88 テストから全 95 テストへ拡充した。

### 変更意図（なぜ変更したか）

* `v0.5.0` で導入した POSIX ラッパー `tools/aico` は、導入先プロジェクトに `.gitattributes` 保護がない状態で Windows の `core.autocrlf=true` 環境からチェックアウト・コミットされると、CRLF 変換により POSIX `sh`（Linux / macOS / Git Bash）で起動不能になる恐れがあったためである。
* 導入先プロジェクトのルート `.gitattributes` へ `# AICO:BEGIN`〜`# AICO:END` ブロックを自動配置・更新し、さらにメンバーごとの OS や `core.autocrlf` 設定に左右されない一律の `doctor` 検証を行うことで、既存 `.gitattributes` ルールと共存しつつラッパーの改行コード事故を防止・早期検知できるようにした。

### 移行要否と具体的な移行手順

* **移行要否**：マイグレーションスクリプト不要（`schema_version: 1` 維持・後方互換の PATCH アップデート）。既存導入先へのルート `.gitattributes` 配置・更新（既存ルールの保持とマーカー内のみの置換）は `installer/upgrade.py` Step 2e により自動で適用される。
* **`v0.5.0` からのアップデート手順**：導入先プロジェクトの統合ブランチ（作業ツリーがクリーンな状態）で以下を実行する。
  1. `tools/aico update`（Windows `cmd.exe` は `tools\aico update`）を実行し、ルート `.gitattributes` の `# AICO:BEGIN`〜`# AICO:END` ブロックおよび `management/scripts/`・`management/01.manual/`・`AGENTS.md` を `v0.5.1` へ更新する。
  2. `tools/aico doctor --strict` を実行する。もし過去に `tools/aico` が Git インデックスへ CRLF で登録されており `i/crlf` の `WARN` が出た場合は、案内に従って `git add --renormalize tools/aico` を実行し、更新差分とあわせてコミットする。
* **新規導入手順**：`v0.5.0` と同様（`install.py` がルート `.gitattributes` を自動配置し、既存の独自 `.gitattributes` があればマーカー外を保持して末尾へ追記する）。

### 検証済み環境および未確認環境

* **検証済み環境**
  * **Linux**：Python 3.13.18（`uv run` 実行環境、システム `python3` 3.14.4） / `uv` 0.13.8 / Git 2.53.0（自動テスト **95/95 OK**［事前 68.078s / 自己適用後 68.220s］、AIco 本体への `v0.5.0` → `v0.5.1` ドッグフーディング自己適用および `tools/aico doctor --strict` **`OK=9 / WARN=0 / ERROR=0`**）
  * **Windows 11（PowerShell / `cmd.exe` / `core.autocrlf=true`）**：Python 3.15.2 / `uv` 0.13.10 / Git 2.56.1.windows.1（管理者権限：自動テスト **95/95 OK**［429.909s］、通常ユーザー権限 `gsudo -i Medium`・開発者モード OFF：全 95 テスト実行 **`OK (skipped=24)`**［425.808s、`subTest` 含む既知の `WinError 1314` シンボリックリンク作成権限スキップのみ］、PowerShell `tools/aico doctor --strict`・`cmd.exe` `tools\aico doctor --strict` **`OK=9 / WARN=0 / ERROR=0`**）
* **未確認環境**
  * PowerShell 7（`pwsh`）実機実行
  * macOS 実機での動作確認
  * 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）すべてを横断したワーカー委譲・同期資産の網羅的実機確認

## [v0.5.0] - 2026-12-18

### 変更内容

* **人用ラッパーの `tools/aico` ＋ `tools/aico.bat`（gradlew / mvnw 方式）への統一と WindowsApps スタブ回避**
  * 配布原本の POSIX シェルラッパーを `template/tools/aico.sh` から拡張子なしの `template/tools/aico`（`#!/usr/bin/env sh`・LF・実行権限付与）へ改名し、`template/tools/aico.bat`（CRLF 維持）と併用することで、Linux・macOS・Windows（Git Bash・PowerShell・`cmd.exe`）間で共通の `tools/aico <機能名>`（`cmd.exe` は `tools\aico <機能名>`）表記へ統一した。
  * `template/tools/aico` に `uv` 不在時の Python 3.11 以上実行可能確認（`_can_run_py3`）および `py -3` / `python` フォールバックを追加し、Windows の Git Bash 非 `uv` 環境で WindowsApps の `python3.exe` スタブが誤起動する問題（`RC=49`）を解消した。
* **インストーラー・アップグレードの `tools/aico` 配置、旧 `tools/aico.sh` 自動削除および安全ガード強化**
  * `installer/install.py` が新規導入時に `tools/aico`（LF・POSIX `0o755`）・`tools/aico.bat`（CRLF）を配置するようにし、配布元 `template/tools/` および導入先 `tools/` のシンボリックリンク・非ディレクトリ・既存衝突を書き込み前に fail-closed 検査するよう強化した。
  * `installer/upgrade.py`（Step 2d）が既存導入先へ `tools/aico`・`tools/aico.bat` を配置／更新（カスタム `management_root` 再適用、配置先が既存シンボリックリンクの場合はリンク自体を除去して実ファイルへ置換）しつつ、既知の旧 AIco 管理ファイル `tools/aico.sh`（シンボリックリンク時はリンク自体のみ）を自動削除して `tools/` 配下の導入先独自ファイルを保護するようにした（非リンクディレクトリ等の不正状態は事前に fail-closed 停止、`--dry-run` 時は作成・更新・置換・削除予定のみ `changed_files` へ計上して実ファイル非変更）。
* **スクリプト案内・`.gitattributes`・ドキュメント・自動テストの整備**
  * `template/management/scripts/{_launcher,doctor,update}.py`・`installer/install.py` の案内・修復メッセージ、`template/AGENTS.md`（保護対象表記を `tools/aico`・`tools/aico.bat` へ更新）、`README.md`、`docs/02.policy/07.script-policy.md`、`docs/03.spec/{01,07,08}`、`docs/04.user-guide/` 全 5 ファイルおよび同期先 `template/management/01.manual/` のコマンド表記を `tools/aico <機能名>` へ統一し、`cmd.exe` の `\` 読み替え注記をガイドへ集約した。
  * リポジトリルートの `.gitattributes` に `tools/aico text eol=lf`・`template/tools/aico text eol=lf` を追記し、`docs/04.user-guide/01.getting-started.md`（同期先 `template/management/01.manual/01.getting-started.md`）の推奨 `.gitattributes` 設定例へも `tools/aico text eol=lf` を追加した。
  * `tests/`（`helpers.py`・`test_daily_scripts.py`・`test_lifecycle.py`・`test_user_guide.py`）に `tools/aico` 実行・POSIX `sh` 直接起動・WindowsApps スタブ回避フォールバック・カスタム `management_root`・`tools/aico.sh` → `tools/aico` アップグレード削除・シンボリックリンク境界・独自ファイル保護・`--dry-run` 非変更・旧表記残存検査テストを追加し、自動テストを全 88 テストへ拡充した。

### 変更意図（なぜ変更したか）

* OS やシェルごとに `tools/aico.sh` と `tools\aico.bat` を使い分ける案内・入力負荷を解消し、`gradlew` / `mvnw` と同じ単一コマンド表記（`tools/aico <機能名>`）で一貫した利用体験を提供するためである。
* Windows の Git Bash 非 `uv` 環境で発生していた WindowsApps `python3.exe` スタブ誤起動（`RC=49`）を防ぎつつ、既存導入先からも手作業不要で安全かつ原子的に `tools/aico.sh` から移行できるようにするためである。

### 移行要否と具体的な移行手順

* **移行要否**：マイグレーションスクリプト不要（`schema_version: 1` 維持・後方互換の MINOR アップデート）。既存導入先の `tools/aico` 新規配置と旧 `tools/aico.sh` の自動削除は `installer/upgrade.py` の Step 2d で自動的に処理される（`tools/` 配下の導入先独自ファイルは保持）。なお、導入先プロジェクト固有のドキュメント・CI・スクリプト・`AGENTS.md` マーカー外等から旧 `tools/aico.sh` を直接呼び出している場合は、アップグレード後に `tools/aico` へ読み替えること。
* **`v0.4.0` からのアップデート手順**：導入先プロジェクトの統合ブランチ（作業ツリーがクリーンな状態）で以下を実行する。
  1. 旧版ラッパーから `tools/aico.sh update`（Windows は `tools\aico.bat update`）を実行し、AIco 由来領域（`tools/aico` 配置・旧 `tools/aico.sh` 自動削除を含む）および `aico_version` を `0.5.0` へ更新する。
  2. 新版ラッパーで `tools/aico doctor --strict`（Windows `cmd.exe` は `tools\aico doctor --strict`）を実行して `ERROR=0` を確認し、更新差分をコミットする。
  3. `.gitattributes` を運用している場合は、Windows 環境での改行コード変換を防ぐため `tools/aico text eol=lf` の追記を推奨する。
* **新規導入手順**：導入先プロジェクトの Git リポジトリルートで以下を実行する。
  1. `uv run --refresh https://raw.githubusercontent.com/sasaki819/AIco/latest/installer/install.py`（特定版固定時は `latest` を `v0.5.0` へ置換）を実行する。
  2. `tools/aico init`（Windows `cmd.exe` は `tools\aico init`）で初期設定・ツール同期・診断を実施し、初回コミットを行う。

### 検証済み環境および未確認環境

* **検証済み環境**
  * **Linux**：Python 3.13.18（`uv run` 実行環境、システム `python3` 3.14.4） / `uv` 0.13.8 / Git 2.53.0（自動テスト **88/88 OK**［事前 59.987s / 自己適用後 59.565s］、AIco 本体への `v0.4.0` → `v0.5.0` ドッグフーディング自己適用および `tools/aico doctor --strict` **`OK=9 / WARN=0 / ERROR=0`**）
  * **Windows 11（PowerShell / `core.autocrlf=true`）**：Python 3.15.2 / `uv` 0.13.10 / Git 2.56.1.windows.1（管理者権限：自動テスト **88/88 OK**［372.845s］、通常ユーザー権限 `gsudo -i Medium`・開発者モード OFF：全 88 テスト実行 **`OK (skipped=21)`**［355.261s、`subTest` 含む既知の `WinError 1314` シンボリックリンク作成権限スキップのみ］、`tools/aico doctor --strict`・`cmd.exe` `tools\aico doctor --strict` **`OK=9 / WARN=0 / ERROR=0`**）
* **未確認環境**
  * PowerShell 7（`pwsh`）実機実行および Windows 実機での `py.exe` ランチャー単体起動（検証環境に `py.exe` 非導入のため、模擬テストおよび実機 `python.exe` フォールバックで確認）
  * macOS 実機での動作確認
  * 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）すべてを横断したワーカー委譲・同期資産の網羅的実機確認

## [v0.4.0] - 2026-12-16

### 変更内容

* **スキル共通ポリシー（3 層分担・委譲基準）・セッションリセット導線・開始時確認の整備**
  * `template/AGENTS.md`（AIco 管理ブロック 30 行）・各 `SKILL.md`・ワーカー定義（`worker-{high,middle,low}.md`）の 3 層で責務を分担し、親セッションの委譲基準（目安：3 ファイル以上の横断調査・編集、試行錯誤を伴う実装・修正、出力の大きい検証、独立レビュー・再確認の必須委譲）、必須 3 語（ゴール・対象範囲・変更可否［読取専用／編集許可範囲］）によるスリム委譲規約、およびレビュー指摘登録・修正・再確認時の編集委譲方針を整備した。
  * 成果物がファイルへ永続化された節目ややり取りが長引いた工程完了時に「このまま続行」と「`/clear`（または新規セッション）後に次スキル実行」を並べて案内するセッションリセット導線を追加し、開始・再開時確認における `aico-manifest.json`・`index.md` の重複読み込みを解消した。
* **`aico-write-markdown` の `references/` 分離とディレクトリ型オプショナルスキル対応**
  * `aico-write-markdown` を常時参照の `SKILL.md`（73 行）と新規長文執筆・推敲時のみ参照する `references/writing-guide.md`（97 行）へ 2 層分離した。
  * `agents_sync.py`・`doctor.py`・`installer/install.py`・`installer/upgrade.py` をディレクトリ型オプショナルスキルに対応させ、`v0.3.0` 以前の単一 `.md` 配置から新ディレクトリ構成へのアップグレード時に既存オーバーレイ保護・再注入および無効化状態維持を保ったまま自動移行できるようにした。
* **スクリプト `--json` 出力のコンパクト化と二重・全件出力のスリム化**
  * `_lib/cli.py`・全 17 機能スクリプト・`installer/install.py`・`installer/upgrade.py` の `--json` 既定出力を 1 行コンパクト JSON へ変更し、整形出力用の `--pretty` オプション（単独指定でも JSON 出力を有効化、`init.py` の非対話判定・`update.py` 経由の転送を含む）を追加した。
  * `worker_models` の未設定警告（全 4 ツール有効・全未設定時最大 21 件）をツール別内訳付きの 1 件 WARN へ集約した。
  * `doctor.py --json` は修復案内を `data.remediations`（非空時のみ出力）へ集約して既定で `data.checks` を省略（`--all-checks` で全件出力可、`installer/upgrade.py` Step 5 も `data.remediations` 優先・`data.checks` フォールバック対応）し、`sync_agents.py` は `changed_count` / `deleted_count`（`--check` 時は `drift_count`）へスリム化した。また、`update_changed_files.py` は固定 4 キー（`A` / `M` / `D` / `R`）の `counts` を導入して既定で `entries` を省略（`--dry-run` / `--verbose` で出力可）、`update_frontmatter.py` は変更差分のみの `updated_fields` 出力へスリム化した。
* **Markdown 箇条書き記号のハイフン（`- `）への全面統一とドキュメント・テスト拡充**
  * 配布原本（`template/`）・`docs/`・`installer/migrations/README.md`・`README.md`・ルート `AGENTS.md`（管理マーカー外）の Markdown 箇条書き記号を `- ` へ全面統一し、`aico-write-markdown`・`docs/01.tips/write-markdown.md`・`docs/03.spec/06.skills.md` へ「`- ` 標準・同一ファイル内統一」を明文化した（`doctor.py`・`ticket_status.py` は既存記録の `* [ ]` チェックリストとの後方互換を維持）。
  * `docs/01.tips/ai-agent-tips.md`（第 4 節「自分が理解できる事をやらせる」追記・書式整備を含む）をはじめ関連仕様書・ユーザーガイドを更新し、自動テストを全 81 テストへ拡充した（あわせて `tests/test_lifecycle.py` のアップグレードテストを現在版 `aico_version` 非依存へ整理し負系エラー理由検証を強化）。

### 変更意図（なぜ変更したか）

* スキル常時読み込み・定型実行時のコンテキスト消費を削減しつつ、委譲基準・手順・出力情報の過不足をなくして AI エージェント協業の再現性を高めるためである。
* AI が生成する新規記録・文書と配布文書間で箇条書き記号を `- ` へ統一して表記揺れを防ぎつつ、既存の管理記録（`* ` / `* [ ]`）との後方互換性を維持するためである。

### 移行要否と具体的な移行手順

* **移行要否**：マイグレーションスクリプト不要（`schema_version: 1` 維持・後方互換の MINOR アップデート）。旧単一ファイル型 `aico-write-markdown.md` の新ディレクトリ構成への切替は `installer/upgrade.py` 組み込み同期で自動移行され、`doctor.py`・`ticket_status.py` は既存記録の `* [ ]` 互換を維持する。なお、`--json` 出力を整形済み（インデント付き）前提で解析している場合や、`doctor.py` の `data.checks`・`update_changed_files.py` の `data.entries` を参照している外部連携では、それぞれ `--pretty`・`--all-checks`・`--verbose` を併用すること。また、旧配列キーを廃止した `sync_agents.py`（`changed_count` / `deleted_count` / `drift_count` へ移行）および `data.frontmatter` から `data.updated_fields` へ変更した `update_frontmatter.py` の出力を参照する外部連携がある場合は新キーへ読み替えること。
* **`v0.3.0` からのアップデート手順**：導入先プロジェクトの統合ブランチ（作業ツリーがクリーンな状態）で以下を実行する。
  1. `tools/aico.sh update`（Windows は `tools\aico.bat update`）を実行し、AIco 由来領域（ディレクトリ型 `aico-write-markdown` への自動移行を含む）および `aico_version` を `0.4.0` へ更新する。
  2. `tools/aico.sh doctor --strict` で `ERROR=0` を確認し、更新差分をコミットする。
* **新規導入手順**：導入先プロジェクトの Git リポジトリルートで以下を実行する。
  1. `uv run --refresh https://raw.githubusercontent.com/sasaki819/AIco/latest/installer/install.py`（特定版固定時は `latest` を `v0.4.0` へ置換）を実行する。
  2. `tools/aico.sh init`（Windows は `tools\aico.bat init`）で初期設定・ツール同期・診断を実施し、初回コミットを行う。

### 検証済み環境および未確認環境

* **検証済み環境**
  * **Linux**：Python 3.13.18（`uv run` 実行環境、システム `python3` 3.14.4） / `uv` 0.13.8 / Git 2.53.0（自動テスト **81/81 OK**［事前 51.477s / 自己適用後 51.580s］、AIco 本体への `v0.3.0` → `v0.4.0` ドッグフーディング自己適用および `tools/aico.sh doctor --strict` **`OK=9 / WARN=0 / ERROR=0`**）
  * **Windows 11（PowerShell / `core.autocrlf=true`）**：Python 3.15.2 / `uv` 0.13.10 / Git 2.56.1.windows.1（管理者権限：自動テスト **81/81 OK**［313.906s］、通常ユーザー権限 `gsudo -i Medium`・開発者モード OFF：全 81 テスト実行 **`OK (skipped=19)`**［321.558s、`subTest` 含む既知の `WinError 1314` シンボリックリンク作成権限スキップのみ］、`tools\aico.bat doctor --strict` **`OK=9 / WARN=0 / ERROR=0`**）
* **未確認環境**
  * macOS 実機での動作確認
  * 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）すべてを横断したワーカー委譲・同期資産の網羅的実機確認

## [v0.3.0] - 2026-12-06

### 変更内容

* **スキル別プロジェクト固有オーバーレイ自動注入機構の導入**
  * 導入先が `<management_root>/custom/skills/<skill-name>.md` へ配置したプロジェクト固有ルールを、`sync_agents.py` が対応する `.agents/skills/<skill-name>/SKILL.md` の末尾専用マーカー領域（`<!-- AICO:OVERRIDE:BEGIN -->` 〜 `<!-- AICO:OVERRIDE:END -->`）へ自動注入し、有効な全ツール同期先（`.claude/skills/`・`.github/skills/` へのミラー同期を含む）へ反映する機構を追加した。
  * 未配置スキルにはマーカーを付与せず、削除または空／空白のみのファイルは次回 `sync_agents.py` でクリーン除去される（べき等性・`--dry-run`・`--check` 対応）。外部シンボリックリンク・破損リンク・非 UTF-8/CRLF・禁止マーカー行（`<!-- AICO:`）に対する入力ガードを備える。
  * `installer/upgrade.py` が `<management_root>/custom/skills/` をプロジェクト固有領域として保護し、既存 `AICO:OVERRIDE` 破損時の事前 fail-closed 停止、コアスキルのベース部生バイト比較による誤差分抑止、および原本差し替え後の自動再注入を行うようにした。
  * `doctor.py` にオーバーレイ未同期・マーカー破損・対象外／無効化済みスキル向け配置警告の非中断検知および `custom/skills/` の論理パス除外を追加した。
* **オプショナルスキル切替機構（`optional_skills`）の導入と `aico-write-markdown` 刷新**
  * `aico-manifest.json` へ任意キー `optional_skills`（6 スキル：`aico-write-markdown`・`aico-archive`・`aico-create-runbook`・`aico-runbook-run`・`aico-ticket-pr`・`aico-feedback`、既定すべて `true`）を追加し、`tools/aico.{sh,bat} init` の `--enable-skills` / `--disable-skills` および対話ウィザードでオフライン往復切替できるようにした（退避原本を `<management_root>/templates/optional-skills/` へ配置）。
  * 旧 `aico-markdown-write` を `aico-write-markdown` へ改名・全面拡充し、規約・スキルの 3 段階優先順位（プロジェクト固有 ＞ AIco 組み込み規約・スキル ＞ 個人（ユーザーレベル）設定・スキル）および同目的重複時の二重適用禁止を `AGENTS.md`・関連スキル・ユーザーガイドへ明文化した。
* **Antigravity ワーカー定義互換性改善と `AGENTS.md` コンパクト化・進行案内改善**
  * `agents_sync.py` の Antigravity ワーカー生成に `subagent: true`・`mainAgent: false`・`tools` リスト出力を追加し（既存の `effort` 除外仕様も維持）、外部 ACP フォールバック方針を仕様書・ガイドへ整備した。
  * `template/AGENTS.md` の AIco 管理ブロックを 23 行構成へコンパクト化し、進行案内の選択提示で単一選択に限りクライアント指定の選択 UI 形式を許容するよう `AGENTS.md`・関連スキル・仕様書を整理した。
* **ドキュメント・ガイド・自動テストの拡充**
  * `docs/01.tips/`（`ai-agent-tips.md`・`write-markdown.md`・`recommended-agents-md.md`）、`docs/03.spec/` 5 ファイル、`docs/04.user-guide/` および `template/management/01.manual/`（オーバーレイ記述例 3 種：GitHub Issues 連携・ADR 起票基準・レビュー委譲先／独自サブエージェントを含む）を更新した。
  * 単体・結合・アップグレード・ガイドテストを拡充し、全 52 テストを通過させた。

### 変更意図（なぜ変更したか）

* AIco 由来領域（`.agents/skills/aico-*`）を直接改造することなく、プロジェクト固有の運用ルール（Issue 連携・ADR 基準・レビュー委譲先等）をスキル単位で安全に上書き・追記し、将来のアップデートでも設定を維持できるようにするためである。
* 導入プロジェクトの規模や運用形態に応じてオプショナルな 6 スキルを着脱できるようにしつつ、`aico-write-markdown` の品質規約を実用レベルへ拡充し、あわせて `AGENTS.md` の常時読み込み負荷を低減するためである。
* Antigravity の実機ワーカー仕様との不整合を解消し、対応 4 ツール横断での再現性を高めるためである。

### 移行要否と具体的な移行手順

* **移行要否**：マイグレーションスクリプト不要（`schema_version: 1` 維持・後方互換の MINOR アップデート）。旧版マニフェストで `optional_skills` が未記載の場合は `installer/upgrade.py` が既定値 `true` で自動補完し、廃止された旧 `aico-markdown-write` スキルも自動削除される。
* **`v0.2.x` からのアップデート手順**：導入先プロジェクトの統合ブランチ（作業ツリーがクリーンな状態）で以下を実行する。
  1. `tools/aico.sh update`（Windows は `tools\aico.bat update`）を実行し、AIco 由来領域・`optional_skills` 補完・`aico-write-markdown` 切替・`AGENTS.md` 管理ブロックおよび `aico_version` を `0.3.0` へ更新する。
  2. `tools/aico.sh doctor --strict` で `ERROR=0` を確認し、更新差分をコミットする（プロジェクト固有文書や記録から旧スキル名 `aico-markdown-write` を参照している場合は `aico-write-markdown` へ読み替えること）。
  3. 必要に応じて `tools/aico.sh init --disable-skills <skill>` でのスキル着脱や、`<management_root>/custom/skills/<skill-name>.md` 作成＋`tools/aico.sh sync_agents` でオーバーレイを適用する。
* **新規導入手順**：導入先プロジェクトの Git リポジトリルートで以下を実行する。
  1. `uv run --refresh https://raw.githubusercontent.com/sasaki819/AIco/latest/installer/install.py`（特定版固定時は `latest` を `v0.3.0` へ置換）を実行する。
  2. `tools/aico.sh init`（Windows は `tools\aico.bat init`）で初期設定・ツール同期・診断を実施し、初回コミットを行う。

### 検証済み環境および未確認環境

* **検証済み環境**
  * **Linux**：Python 3.14.4 / `uv` 0.13.8 / Git 2.53.0（自動テスト 52/52 OK、AIco 本体への `v0.2.2` → `v0.3.0` ドッグフーディング自己適用および `doctor --strict` `OK=9 / WARN=0 / ERROR=0`）
  * **Windows 11（PowerShell / `core.autocrlf=true`）**：Python 3.15.2 / `uv` 0.13.10 / Git 2.56.1.windows.1（管理者権限：自動テスト 52/52 OK、通常ユーザー権限 `gsudo -i Medium`・開発者モード OFF：50 ok / 2 skipped、`tools\aico.bat doctor --strict` `OK=9 / WARN=0 / ERROR=0`）
* **未確認環境**
  * macOS 実機での動作確認
  * 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）すべてを横断したワーカー委譲・同期資産の網羅的実機確認

## [v0.2.2] - 2026-12-03

### 変更内容

* **`<管理ルート>/scripts/.gitignore` の標準配布（除外設定）**
  * `template/management/scripts/.gitignore`（内容：`__pycache__/`・`*.py[cod]`、UTF-8・LF）を AIco 管理ファイルとして追加し、導入先リポジトリルートの `.gitignore` へ手を入れずに Python バイトコードキャッシュを Git 追跡対象から除外できるようにした。
  * 新規導入（カスタム `--management-root` を含む）および既存導入先での `tools/aico.{sh,bat} update` の双方で自動配置・ミラー同期される。あわせて `installer/install.py`・`installer/upgrade.py` のキャッシュ除外対象を `*.pyc`・`*.pyo`・`*.pyd` へ統一した。
* **Python バイトコードキャッシュ生成の多層抑止**
  * `template/management/scripts/_launcher.py` および同配下の全 17 機能スクリプト（計 18 ファイル）において、`_lib` を import する前に `sys.dont_write_bytecode = True` を設定し、`tools/aico.{sh,bat}` 経由だけでなく AI スキルからの `uv run <管理ルート>/scripts/*.py` 直接実行や `python3` / `py -3` 実行でも `__pycache__/`・`*.pyc` が生成されないようにした。
  * 補助防御として `template/tools/aico.sh`・`template/tools/aico.bat` に `PYTHONDONTWRITEBYTECODE=1` を、`installer/install.py`・`installer/upgrade.py` 冒頭にも `sys.dont_write_bytecode = True` を設定した。
* **`doctor.py` による追跡済みキャッシュ検知と修復案内**
  * `template/management/scripts/doctor.py` の Category 3（`コンテキスト・配置構造`）に、`git ls-files -z -- <管理ルート>/scripts` による Git 追跡済み `__pycache__/`・`*.py[cod]` の検知を追加した。1 件以上検出した場合は `WARN` と実測パスにもとづく `git rm -r --cached <対象パス...>` 修復手順を出力する。
  * `installer/upgrade.py` のテキスト出力モードでも Step 5（`doctor.py`）の診断サマリー（`OK/WARN/ERROR`）および警告・修復案内を出力するようにし、`tools/aico.{sh,bat} update` 実行時に追跡済みキャッシュ警告を見落とさないようにした。
* **仕様書・自動テストの整備**
  * `docs/03.spec/07.scripts.md`・`docs/03.spec/08.adoption-and-migration.md` を更新し、`tests/test_daily_scripts.py`・`tests/test_lifecycle.py` にキャッシュ非生成・`.gitignore` 配布／LF 正規化・`doctor` 追跡検知と解除後回復・アップグレード反映を検証するテストを追加した（計 40 テスト）。

### 変更意図（なぜ変更したか）

* 適用先プロジェクト（ルート `.gitignore` に `__pycache__/` を持たない非 Python リポジトリ等）からのフィードバックにより、`install.py` → `tools/aico.sh init` → 初回コミット時に `management/scripts/_lib/__pycache__/*.pyc` が生成されて初回コミットへ混入し、以後のスクリプト実行でも未追跡キャッシュが残存する事象が判明したためである。
* 導入先の作業ツリーやリポジトリ設定（ルート `.gitignore`）へ影響を与えずにキャッシュ生成・混入を根本防止しつつ、すでに `.pyc` を追跡してしまった既存導入先でも `doctor` で確実に検知・修復できるようにするためである。

### 移行要否と具体的な移行手順

* **移行要否**：マイグレーションスクリプト不要（既存記録や設定ファイルの構造変換を伴わない後方互換の PATCH アップデート）。
* **`v0.2.0` / `v0.2.1` からのアップデート手順**：導入先プロジェクトの統合ブランチ（作業ツリーがクリーンな状態）で以下を実行する。
  1. `tools/aico.sh update`（Windows は `tools\aico.bat update`）を実行し、`management/scripts/.gitignore`・各スクリプト・`tools/aico.{sh,bat}` および `aico_version` を `v0.2.2` へ更新する。
  2. `tools/aico.sh doctor`（または `tools/aico.sh doctor --strict`）を実行し、`scripts/` 配下の追跡済みバイトコードキャッシュに対する `WARN` が報告された場合は、案内に従い `git rm -r --cached <対象パス...>` で追跡を解除したうえで更新差分をコミットする。
* **新規導入手順**：導入先プロジェクトの Git リポジトリルートで以下を実行する。
  1. `uv run --refresh https://raw.githubusercontent.com/sasaki819/AIco/latest/installer/install.py`（特定版固定時は `latest` を `v0.2.2` へ置換）を実行する。
  2. `tools/aico.sh init`（Windows は `tools\aico.bat init`）で初期設定・ツール同期・診断を実施し、初回コミットを行う。

### 検証済み環境および未確認環境

* **検証済み環境**
  * **Linux**：Python 3.14.4 / `uv` 0.13.8 / Git 2.53.0（自動テスト 40/40 OK、AIco 本体への `v0.2.1` → `v0.2.2` ドッグフーディング自己適用および `doctor --strict` `OK=9 / WARN=0 / ERROR=0`）
  * **Windows 11（PowerShell / `core.autocrlf=true`）**：Python 3.15.2 / `uv` 0.13.10 / Git 2.56.1.windows.1（管理者権限：自動テスト 40/40 OK、通常ユーザー権限 `gsudo -i Medium`・開発者モード OFF：38 ok / 2 skipped、`tools\aico.bat` および `.gitignore` を含む CRLF→LF 配布正規化・フレッシュクローン検証を含む）
* **未確認環境**
  * macOS 実機での動作確認
  * 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）すべてを横断したワーカー委譲・同期資産の網羅的実機確認

## [v0.2.1] - 2026-12-02

### 変更内容

* **生成 AI 関連用語の定義と類似語統制の追加（ポリシー・仕様書整合）**
  * `docs/02.policy/02.glossary-and-overview.md` に「4. 生成AI関連の基本用語（実行基盤・構成要素）」（11 語：AIツール・モデル・実行ハーネス・コンテキスト・セッション・独立コンテキスト・コンテキストファイル・スキル・サブエージェント／ワーカー・推論強度・ユーザーレベル設定）および「5.2. 生成AI・ツール機能」（9 語の類似語使い分け）を追加した。
  * `docs/03.spec/05.agent-config.md` の軽微な表記揺れ（`条件付き指示ルール` → `条件付きの指示ルール`）をポリシーの採用語へ統一した。
* **おすすめ `worker_models` 設定ガイドの定期見直し反映**
  * `docs/04.user-guide/05.worker-models.md` および `template/management/01.manual/05.worker-models.md` の最終確認日・見出し日付を `2026-11-28` 時点へ同期更新した（対象 4 ツールとも現行推奨設定を維持）。
* **AIco 本体の運用整備**
  * `worker_models` おすすめ設定の定期見直し手順を Runbook（`management/05.runbooks/review-worker-models/runbook.md`）として整備し、AIco 本体リポジトリの `management/aico-manifest.json` およびワーカー定義を最新おすすめ設定へ同期した。

### 変更意図（なぜ変更したか）

* コンテキストファイル・実行ハーネス・スキル・サブエージェントなど、ツールや利用者によって呼称や意味の範囲が異なりやすい生成 AI 関連用語について、AIco における共通の定義と使い分けを明確化し、人と AI の認識齟齬を防ぐためである。
* 4 ツール（Claude Code・Codex・Antigravity・GitHub Copilot）の最新モデル・推論強度仕様の定期確認結果を配布マニュアルへ反映し、導入先ユーザーが鮮度の高い設定例を参照できるようにするためである。

### 移行要否と具体的な移行手順

* **移行要否**：マイグレーションスクリプト不要（既存記録や設定ファイルの構造変換を伴わない後方互換の PATCH アップデート）。
* **`v0.2.0` からのアップデート手順**：導入先プロジェクトの統合ブランチ（作業ツリーがクリーンな状態）で以下を実行する。
  1. `tools/aico.sh update`（Windows は `tools\aico.bat update`）を実行し、AIco 由来領域（`management/01.manual/05.worker-models.md` 等）および `aico_version` を `v0.2.1` へ更新する。
  2. `tools/aico.sh doctor`（または `tools/aico.sh doctor --strict`）で `ERROR` 0 件を確認し、更新差分をコミットする。
* **新規導入手順**：導入先プロジェクトの Git リポジトリルートで以下を実行する。
  1. `uv run --refresh https://raw.githubusercontent.com/sasaki819/AIco/latest/installer/install.py`（特定版固定時は `latest` を `v0.2.1` へ置換）を実行する。
  2. `tools/aico.sh init`（Windows は `tools\aico.bat init`）で初期設定・ツール同期・診断を実施し、初回コミットを行う。

### 検証済み環境および未確認環境

* **検証済み環境**
  * **Linux**：Python 3.14.4 / `uv` 0.13.8 / Git 2.53.0（自動テスト 38/38 OK、AIco 本体への `v0.2.0` → `v0.2.1` ドッグフーディング自己適用および `doctor --strict` `OK=9 / WARN=0 / ERROR=0`）
  * **Windows 11（PowerShell / `core.autocrlf=true`）**：Python 3.15.2 / `uv` 0.13.10 / Git 2.56.1.windows.1（管理者権限：自動テスト 38/38 OK、通常ユーザー権限 `gsudo -i Medium`・開発者モード OFF：36 ok / 2 skipped、`tools\aico.bat` および CRLF 配布正規化・フレッシュクローン検証を含む）
* **未確認環境**
  * macOS 実機での動作確認
  * 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）すべてを横断したワーカー委譲・同期資産の網羅的実機確認

## [v0.2.0] - 2026-11-27

### 変更内容

* **初見ユーザー向けガイド整備とマニュアル構成刷新**
  * `docs/04.user-guide/` および `template/management/01.manual/` を 5 冊構成（`01.getting-started.md`・`02.tutorial.md`・`03.cheatsheet.md`・`04.user-guide.md`・`05.worker-models.md`）へ拡充・完全一致同期し、旧 `getting-started.md`・`workflow-reference.md` を廃止した。
  * `README.md` および `template/AGENTS.md` の導入・ユーザーガイド導線を刷新した。
* **導入・初期設定ツールとエージェント同期の UX 改善**
  * `installer/install.py` に導入から初期設定まで連続実行できる `--init` ショートカットオプションを追加した。
  * `template/management/scripts/init.py` に `--pr-template` オプションを追加し、`aico-manifest.json` の任意項目 `pr_template`・PR/MR テンプレート雛形（`template/management/templates/pr-template.md`）・`aico-ticket-pr` スキルの `pr_template` 参照対応を整備した。あわせてテキストモード出力時の WARN 重複および標準出力／標準エラー出力の分離を修正した。
  * Antigravity および GitHub Copilot 向けのワーカー定義出力仕様（`template/management/scripts/_lib/agents_sync.py`）を最新ツール仕様へ整合した。
* **レビューフロー・クローズ手順・品質ゲート・AI 進行案内の改善**
  * `aico-review` スキルおよび `create_review_finding.py` で、独立ワーカーレビューに加えて人間レビュー指摘の記録にも対応した。
  * `template/AGENTS.md` および各スキルに進行案内・番号付き選択肢提示・行動ガードレール（スコープ外修正禁止、検証前チェック禁止、最小コンテキスト読み込み）を追加した。
  * `template/management/scripts/doctor.py` に完了チケットの未チェック AC 検知、見送り指摘（`status: cancelled`）の理由空欄検知、`pr_template` のリポジトリ外参照・シンボリックリンク境界検査などの品質ゲートを追加した。
  * `update_changed_files.py` を既定で未コミット／未追跡変更も取り込む仕様（`--committed-only` オプション追加）へ改善し、状態遷移ルールの正規化（同一フェーズ複数ラウンドの `re-reviewing` → `reviewing`、調査専用 `planning` → `closing` 等）、自動生成マーカー前後の空行規約および Markdown 強制改行（末尾半角スペース 2 個）を整備した。
* **Windows ネイティブ環境の改行・テスト・シンボリックリンク互換性対応**
  * リポジトリルートへ `.gitattributes` を新設し、Markdown・Python・JSON・シェルスクリプト・TOML 等を LF、`.bat` を CRLF に統一した。
  * `installer/install.py`・`installer/upgrade.py` のファイル配布処理に改行正規化（テキスト資産は LF、`tools/aico.bat` は CRLF）を導入した。
  * 自動テストスイート（`tests/`、計 38 テスト）を Windows ネイティブ環境（`tools/aico.bat`、`WinError 1314` 時の明示スキップ、`git`・`uv` 同居環境耐性、UTF-8 `.cmd` シム）、将来の版上げに依存しない構成、および配布原本 3 箇所のバージョン一致検証へ拡充した。

### 変更意図（なぜ変更したか）

* 初見ユーザーが迷わず導入から最初の 1 チケット完走まで到達できるよう、導入手順・ガイド構成・AI の進行案内を一貫して分かりやすくするためである。
* 人間レビュー指摘の受け皿や完了前品質ゲートを仕組みとして組み込み、協業ワークフローの抜け漏れ防止と使いやすさを両立するためである。
* Windows PowerShell および Git for Windows 既定設定（`core.autocrlf=true`）環境でも、Linux と同様に導入・初期設定・診断・自動テストが一貫して動作するクロスプラットフォーム互換性を確保するためである。

### 移行要否と具体的な移行手順

* **移行要否**：マイグレーションスクリプト不要（既存記録や設定ファイルの構造変換を伴わない後方互換の MINOR アップデート。新規任意項目 `pr_template` は未設定時に `""` として扱われる）。
* **`v0.1.0` からのアップデート手順**：導入先プロジェクトの統合ブランチ（作業ツリーがクリーンな状態）で以下を実行する。
  1. `tools/aico.sh update`（Windows は `tools\aico.bat update`）を実行し、AIco 由来領域（`AGENTS.md` マーカー内・スキル・スクリプト・マニュアル・テンプレート）を `v0.2.0` へ更新する。
  2. `tools/aico.sh doctor`（または `tools/aico.sh doctor --strict`）で `ERROR` 0 件を確認し、更新差分をコミットする。
  3. 任意で PR/MR テンプレートを利用する場合は `tools/aico.sh init --pr-template .github/pull_request_template.md` 等を実行する。
* **新規導入手順**：導入先プロジェクトの Git リポジトリルートで以下を実行する。
  1. `uv run --refresh https://raw.githubusercontent.com/sasaki819/AIco/latest/installer/install.py`（特定版固定時は `latest` を `v0.2.0` へ置換）を実行する。
  2. `tools/aico.sh init`（Windows は `tools\aico.bat init`）で初期設定・ツール同期・診断を実施し、初回コミットを行う。

### 検証済み環境および未確認環境

* **検証済み環境**
  * **Linux**：Python 3.14.4 / `uv` 0.13.8 / Git 2.53.0（自動テスト 38/38 OK、AIco 本体への `v0.1.0` → `v0.2.0` ドッグフーディング自己適用および `doctor --strict` `OK=9 / WARN=0 / ERROR=0`）
  * **Windows 11（PowerShell / `core.autocrlf=true`）**：Python 3.15.2 / `uv` 0.13.10 / Git 2.56.1.windows.1（管理者権限：自動テスト 38/38 OK、通常ユーザー権限 `gsudo -i Medium`・開発者モード OFF：36 ok / 2 skipped、`tools\aico.bat` および CRLF 配布正規化・フレッシュクローン検証を含む）
* **未確認環境**
  * macOS 実機での動作確認
  * 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）すべてを横断したワーカー委譲・同期資産の網羅的実機確認

## [v0.1.0] - 2026-11-24

### 変更内容

* **配布テンプレート（`template/`）の新規整備**
  * ルートコンテキスト雛形（`AGENTS.md`・`CLAUDE.md`）および人用ラッパー（`tools/aico.sh`・`tools/aico.bat`）を実装した。
  * 初期マニフェスト（`management/aico-manifest.json`）、ダッシュボード／各区分 `index.md`、利用マニュアル（`01.manual/`）、記録・ワーカーテンプレート（`templates/`）を整備した。
* **標準21スキル（`template/.agents/skills/aico-*/SKILL.md`）の新規実装**
  * 共通・運用系4スキル、記録・手順系4スキル、チケット系9スキル、レビュー系4スキルの計21スキルを整備した。
* **運用スクリプト群（`template/management/scripts/`）の新規実装**
  * Python 標準ライブラリのみで動作する共通ライブラリ（`_lib/` 13モジュール）、ランチャー（`_launcher.py`）、日常運用15スクリプト（記録作成7本・レビュー履歴・frontmatter検証更新・変更ファイル一覧・一覧再生成・チケット照会・アーカイブ＆双方向リンク追従・エージェント同期・7カテゴリ総合診断 `doctor.py`）、および設定／更新入口（`init.py`・`update.py`）を実装した。
* **導入・アップデート・マイグレーション基盤（`installer/`）の新規実装**
  * スタンドアロン導入スクリプト（`installer/install.py`）、段階的アップデート・連鎖マイグレーションエンジン（`installer/upgrade.py`）、およびマイグレーション規約（`installer/migrations/README.md`）を実装した。
* **自動テストスイート（`tests/`）の新規実装**
  * `_lib/` 単体テスト、日常運用15スクリプト＋ラッパーの結合テスト、および導入・設定・アップデート・複数版連鎖マイグレーションの結合テスト（計25テスト）を整備した。

### 変更意図（なぜ変更したか）

* AI エージェントと人間が協働するプロジェクトにおいて、議論・意思決定（ADR）・タスク実行（チケット）・定型手順（Runbook）・独立レビューを一貫した規約で継続運用し、複数 AI ツール（Claude Code / Codex / Antigravity / GitHub Copilot）間で迷わず再現可能にするための初版実装を行うためである。
* 導入先リポジトリの既存資産を破壊せず安全に導入・カスタマイズ・バージョンアップできるよう、配布原本（`template/`）・導入移行エンジン（`installer/`）・運営領域を分離した構成とした。

### 移行要否と具体的な移行手順

* **移行要否**：不要（初版リリースのため移行元バージョンは存在しない）。
* **新規導入手順**：導入先プロジェクトの Git リポジトリルートで以下を実行する。
  1. `uv run https://raw.githubusercontent.com/sasaki819/AIco/v0.1.0/installer/install.py`（またはローカルクローンから `python3 /path/to/aico/installer/install.py`）を実行して初期資材を配置する。
  2. `tools/aico.sh init`（Windows は `tools\aico.bat init`）を実行し、統合ブランチ・利用ツール・配布元 URL・`worker_models` を設定・同期する。
  3. `tools/aico.sh doctor` で `ERROR` 0件を確認して初回コミットを行う。

### 検証済み環境および未確認環境

* **検証済み環境**
  * OS / ランタイム：Linux / Python 3.14.4 / `uv` 0.13.8 / Git 2.53.0
  * 検証範囲：自動テスト25件全通過（`uv` なし Python 直接フォールバック・日本語および空白を含むパス・ローカル clone／`.git` なしアーカイブ／模擬リモート Git の3系統・複数版連鎖マイグレーションを含む）、および AIco 本体への初回ドッグフーディング自己適用＋`doctor` 診断
* **未確認環境**
  * Windows 実機での `tools/aico.bat` 実行および改行・文字コード動作確認
  * 各 AI ツール実機（Claude Code / Codex / Antigravity / GitHub Copilot）での `AGENTS.md`・スキル・ワーカー定義の実際の読込・委譲動作確認
