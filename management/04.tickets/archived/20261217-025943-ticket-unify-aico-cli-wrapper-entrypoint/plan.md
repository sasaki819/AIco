# 作業計画

## 合意した仕様

### 1. 人用ラッパー原本（`template/tools/`）

- `template/tools/aico.sh` を拡張子なしの `template/tools/aico`（Git 実行権限 `100755`・UTF-8 BOM なし・LF・**POSIX `sh` 互換：`#!/usr/bin/env sh`、`set -eu`、`dirname "$0"`**）へ改名し、`pipefail`・`BASH_SOURCE[0]` 等の `bash` 固有構文を排除して `sh tools/aico` や `dash`／最小コンテナの `/bin/sh` 環境でも動作する構成とし、`template/tools/aico.bat`（`100644`・CRLF・自己更新耐性の丸括弧ブロック）との 2 ファイル構成とする。
- `template/tools/aico` は既存の 3 環境変数（`PYTHONUTF8=1`・`PYTHONIOENCODING=utf-8`・`PYTHONDONTWRITEBYTECODE=1`）、`AICO_DEFAULT_MANAGEMENT_ROOT="management"`（`AICO_MANAGEMENT_ROOT` 上書き対応）、および `uv run` 最優先実行を維持する。
- `uv` 不在時のフォールバックでは `command -v` の存在確認だけでなく `_can_run_py3` により実行可能確認とバージョン確認（`sys.version_info >= (3, 11)`、`</dev/null >/dev/null 2>&1` で stdin 非消費・stderr 抑止）を行い、`python3` → `py -3` → `python` の順で探索する。これにより Windows Git Bash 非 `uv` 環境で WindowsApps の Microsoft Store スタブ `python3.exe`（`RC=49`）を回避して `py -3` へフォールバックできる。
- いずれも利用不可時のエラーメッセージは `Error: Neither 'uv' nor Python 3.11+ ('python3'/'py -3'/'python') was found in PATH.` へ更新する。

### 2. インストーラーおよびアップグレード移行（`installer/install.py`・`installer/upgrade.py`）

- **`installer/install.py`**：
  - 事前検証（fail-closed）で配布元 `template/tools` が非シンボリックリンクのディレクトリ（`not tools_src.is_symlink() and tools_src.is_dir()`）であり、各原本 `template/tools/aico`・`template/tools/aico.bat` が非シンボリックリンクの通常ファイル（`not src_w.is_symlink() and src_w.is_file()`、外部／破損シンボリックリンク拒否）であること、導入先 `tools/` が既存の場合はシンボリックリンク・非ディレクトリでないこと、および `tools/aico`・`tools/aico.bat` の既存衝突（`exists() or is_symlink()` で破損シンボリックリンクも検知）を検査する。
  - Step 3 で `tools/aico`（LF・POSIX `0o755`）および `tools/aico.bat`（CRLF）を `_rewrite_wrapper_root` 適用後に原子配置する。
  - docstring・既存導入済みエラー（L550・L559）・完了案内（L855-856）を `tools/aico init` / `tools/aico update` へ統一する。
- **`installer/upgrade.py`（Step 2d）**：
  - 事前検証（fail-closed）で配布元 `template/tools` が非シンボリックリンクのディレクトリ（`not tools_src.is_symlink() and tools_src.is_dir()`）かつ各原本 `template/tools/{aico,aico.bat}` が非シンボリックリンクの通常ファイル（`not src_w.is_symlink() and src_w.is_file()`、外部／破損シンボリックリンク拒否）であること、導入先 `tools/` がシンボリックリンク・非ディレクトリでないこと、`tools/aico`・`tools/aico.bat`・旧 `tools/aico.sh` が非シンボリックリンクのディレクトリでないことを検査し、違反時はファイル変更前に `UpgradeError` で停止する。
  - 処理順序は **① `tools/aico`（LF・`0o755`）と `tools/aico.bat`（CRLF）の作成／更新 → ② 旧 `tools/aico.sh` のみ削除** とする。
  - 配置先 `tools/aico`・`tools/aico.bat` は `_mirror_tree`（`installer/upgrade.py` L715-718）と同方式で処理する。事前に `was_symlink = dst_w.is_symlink()` を判定し、本実行（`not dry_run`）時は `_write_text_atomic` より先に `_remove_symlink(dst_w)` でリンク自体を除去してから実ファイルを書き込む。`changed` への計上条件は `_write_text_atomic(...) or (dry_run and was_symlink)` とし（リンク先の内容が偶発的に `w_text` と一致する既存シンボリックリンクであっても `--dry-run` 時に取りこぼさない）、記録パスは `_to_posix_rel`（`resolve()` 経由でリンク先パスを誤記録する）ではなく L22 の `legacy_sh` と同じく `_logical_rel(dst_w, repo_root)`（`"tools/aico"`・`"tools/aico.bat"`）を使用する。
  - 旧 `tools/aico.sh` の削除は既知の単一ファイル `repo_root / "tools" / "aico.sh"` のみを対象とし（`tools/` 全体へ `_mirror_tree` や空ディレクトリ掃除を適用しない）、導入先独自ファイルは一切保護する。破損・有効シンボリックリンクはリンク自体のみ `_remove_symlink` で削除し、`changed` へは `_logical_rel(legacy_sh, repo_root)`（`"tools/aico.sh"`）を記録する。非存在時は何もしない（冪等）。
  - `--dry-run` 時は実ファイルを作成・更新・置換・削除せず、作成・更新・置換または削除予定がある場合のみ `changed_files` へ該当論理パスを `_logical_rel` で計上する（例：旧 `tools/aico.sh` からの移行時は `"tools/aico"` および `"tools/aico.sh"`、移行済みかつ内容一致時は計上なし）。

### 3. スクリプト案内・ドキュメント・`.gitattributes`・規約の統一

- **配布スクリプト案内・修復メッセージ**：
  - `template/management/scripts/_launcher.py`（L6・L57-58）、`template/management/scripts/update.py`（L130）、`template/management/scripts/doctor.py`（全 15 行・計 16 トークン：`tools/aico.sh` 15 件［L289 の 2 件を含む］および L270 の `tools/aico.{sh,bat}` 1 件）のコマンド表記を `tools/aico`（`tools/aico <機能名>` または `tools/aico` / `tools/aico.bat`）へ統一する（`doctor.py` に新規の `tools/` 検査項目は追加しない）。
- **ドキュメント・ユーザーガイド・マニュアル**：
  - `README.md`（L22-23）、`docs/02.policy/07.script-policy.md`（L47）、`docs/03.spec/01.directory-and-naming.md`（L33-34・L107）を `tools/aico` + `tools/aico.bat` 構成および `tools/aico <機能名>` 表記へ更新する。
  - `docs/03.spec/07.scripts.md`（11 行・計 20 トークン：`tools/aico.sh` 10 件・`tools/aico.bat` 8 件［うち L137 の `cmd.exe` 自己更新丸括弧ブロック仕様 2 件は維持］・`tools/aico.{sh,bat}` 1 件・`tools/aico.*` 1 件）を更新し、コマンド表記統一に加えて L129・L131 のランタイム解決仕様を `tools/aico`（POSIX `sh` 互換、`python3` → `py -3` → `python` の `sys.version_info >= (3, 11)` 実行可能確認による WindowsApps スタブ回避）および `tools/aico.bat`（`py -3` → `python`）へ改訂する。
  - `docs/03.spec/08.adoption-and-migration.md`（21 行・計 36 トークン：`tools/aico.sh` 21 件・`tools/aico.bat` 9 件・`tools/aico.{sh,bat}` 3 件・`tools/aico.*` 3 件）を更新し、コマンド表記統一・保護対象・旧 `tools/aico.sh` 安全削除仕様（L234）に加え、L96（`uv` 不在時のフォールバック記述）、L122（LF 正規化対象の例示へ拡張子なし `tools/aico` を明記）、および L264（`update.py` / `upgrade.py` の必須検証ケース表へ旧 `tools/aico.sh` 削除・独自ファイル保護・シンボリックリンク置換・`--dry-run` 検証を追記）を改訂する。
  - `docs/04.user-guide/` 全 5 ファイルのコマンド例を `tools/aico <機能名>` へ統一し、`01.getting-started.md` および `03.cheatsheet.md` へ「Windows のコマンドプロンプト（`cmd.exe`）では `tools\aico` を使用する（PowerShell・Git Bash・macOS・Linux では `tools/aico` のまま実行可能）」旨を集約注記し、`05.worker-models.md` L65 等の個別読み替え行を整理する。
  - `docs/04.user-guide/` の更新内容を `template/management/01.manual/` へ完全一致同期する。
- **保護対象表記と `.gitattributes`**：
  - `template/AGENTS.md`（L12、40 行以内制約維持）・`docs/03.spec/01.directory-and-naming.md`・`docs/03.spec/08.adoption-and-migration.md` の保護対象 `tools/aico.*` を `` `tools/aico`・`tools/aico.bat` `` へ明確化する。
  - リポジトリルートの `.gitattributes` へ `tools/aico text eol=lf` および `template/tools/aico text eol=lf` を追加する（既存 `*.sh`・`*.bat` 等は維持）。
  - `docs/04.user-guide/01.getting-started.md`（同期先 `template/management/01.manual/01.getting-started.md`）の推奨 `.gitattributes` 例へ `tools/aico text eol=lf` を追加する。

### 4. 対象外（本チケットで変更しない領域）

- ルート直下の AIco 運営領域（`tools/aico.sh`・`management/01.manual/`・`management/scripts/`・`.agents/` 等）は配布原本分離規約に従い手作業で改造せず、次版リリース時の自己適用（`update --source .`）へ委ねる。
- 本体 `AGENTS.md`（マーカー外 L36）および `management/05.runbooks/`（`release-version/runbook.md`・`review-worker-models/runbook.md`）は、統合ブランチ更新責務および次版リリース時の `tools/aico.sh update --source .` ブートストラップ手順との整合を保つため、本チケット対象外とし、次版リリースの自己適用完了後に `main` 上で改訂する。
- `CHANGELOG.md` のリリースエントリ記載およびバージョン番号更新はリリース Runbook 側で実施する。

## ステップ一覧

- [x] **Step 1：`template/tools/aico` 改名と POSIX `sh` 互換化・非 `uv` フォールバック補強** — `template/tools/aico.sh` を `template/tools/aico`（`100755`・LF・`#!/usr/bin/env sh`・`set -eu`・`dirname "$0"` による POSIX `sh` 互換）へ改名し、`_can_run_py3`（`python3` → `py -3` → `python`、3.11+・`</dev/null`）とエラー文言更新を実装する
- [x] **Step 2：`installer/install.py` の更新** — 配布元 `template/tools` の `is_dir()`・原本 `is_file()`（非シンボリックリンク）事前検査、導入先 `tools/`・`tools/{aico,aico.bat}` 衝突検査（破損シンボリックリンク含む）・配置・エラー／完了案内メッセージ統一を実装する
- [x] **Step 3：`installer/upgrade.py` の更新** — Step 2d へ配布元 `is_dir()`/`is_file()`・導入先事前 fail-closed 検証、`_logical_rel`＋`_write_text_atomic(...) or (dry_run and was_symlink)` による `tools/aico`・`tools/aico.bat` の作成／更新（シンボリックリンク置換対応）、および旧 `tools/aico.sh` のみ安全削除（独自ファイル保護・`--dry-run` 変更予定時のみ計上・冪等性）を実装する
- [x] **Step 4：配布スクリプト案内メッセージの統一** — `template/management/scripts/_launcher.py`・`doctor.py`（L270 の `tools/aico.{sh,bat}` 含む全 15 行・16 トークン）・`update.py` の全コマンド案内・修復メッセージを `tools/aico` 表記へ更新する
- [x] **Step 5：`.gitattributes`・`README.md`・`template/AGENTS.md`・ポリシー・仕様書の更新** — `.gitattributes` 補強、`README.md`・`template/AGENTS.md`・`docs/02.policy/07.script-policy.md`・`docs/03.spec/01.directory-and-naming.md`・`docs/03.spec/07.scripts.md`（L129・L131 ランタイム解決順含む）・`docs/03.spec/08.adoption-and-migration.md`（L96・L122・L234・L264 含む）を新仕様へ更新する
- [x] **Step 6：ユーザーガイドと配布マニュアルの更新・同期** — `docs/04.user-guide/` 全 5 ファイルの表記統一・`cmd.exe` 注記集約・`.gitattributes` 例補強を行い、`template/management/01.manual/` へ完全一致コピーする
- [x] **Step 7：自動テストの更新と拡充** — `tests/helpers.py`・`tests/test_daily_scripts.py`（POSIX 直接起動 `[str(wrapper), ...]`・`sh` 起動・Windows 用 Git Bash 明示解決ヘルパーによる `System32\bash.exe` 誤検出回避）・`tests/test_lifecycle.py`（`_poison_newlines` の拡張子なし `aico` 対象化・POSIX 限定の `st_mode & 0o111` 検証含む）・`tests/test_user_guide.py`（`.gitattributes`・`01.getting-started.md`・`template/tools/aico` Git インデックスモード `100755`／LF・`tools/aico.sh` 残存ゼロ切り分け検証）を更新・追加する
- [x] **Step 8：クロスプラットフォーム検証と整合確認** — Linux（`python3 -m unittest discover -s tests -v`・`doctor.py --strict`・`diff -ru docs/04.user-guide template/management/01.manual`）および Windows 11 検証環境（`ssh win11` 管理者権限および `gsudo -i Medium` 通常ユーザー権限での全自動テスト・Git Bash 非 `uv` スタブ回避の実機確認）を実施し、一時ファイルをクリーン化する

## 検証方針

### 自動テスト確認観点

1. **ラッパー単体・非 `uv` フォールバック（`tests/test_daily_scripts.py`）**：
   - `tools/aico` / `tools/aico.bat` の日本語・空白パス、引数転送、終了コード透過、非 TTY 時の `_launcher.py` 出力（`使い方: tools/aico `・`aico.sh` 不在）、`PYTHONDONTWRITEBYTECODE=1` 維持。
   - POSIX 環境では `run_wrapper` 経由だけでなく、`[str(wrapper), ...]` による直接起動（shebang 行と `0o755` 実行権限の実動作検証）および `sh <wrapper>` による POSIX `sh` 互換起動を少なくとも各 1 ケース検証する。
   - 模擬 WindowsApps スタブ（`python3` が `exit 49`）環境で `py -3` → `python` へフォールバックし、非 TTY `stdin` を消費せず `__pycache__` 非生成で成功すること、全滅時は `RC=1` かつ `'python3'/'py -3'/'python'` 案内を出力すること。
   - Windows 上で POSIX ラッパーを起動するテストでは、`tests/test_daily_scripts.py` L742-780 の `_find_git_exe_dir_without_uv` と同様に `git --exec-path` 等から Git Bash を明示解決し、`C:\Windows\System32\bash.exe`（WSL）を掴まないこと（Git Bash 未検出環境のみ理由付きでスキップ）。
   - `doctor.py`・`update.py` の修復／エラーメッセージに `tools/aico.sh` および `tools/aico.{sh,bat}` が残存しないこと。
2. **導入・移行ライフサイクル（`tests/test_lifecycle.py`）**：
   - `install.py`：`tools/aico`（LF、POSIX `os.name != "nt"` では `st_mode & 0o111` 実行権限確認・Windows では NTFS 上の POSIX 実行ビット不問）・`tools/aico.bat`（CRLF）の新規配置、カスタム `--management-root` 反映、既存ファイル／破損シンボリックリンク衝突時および配布元非通常ファイル時の `RC=1` 非変更停止、完了案内の `tools/aico init` 統一。
   - `upgrade.py`：旧 `tools/aico.sh` + `tools/aico.bat` 構成からのアップグレードで `tools/aico` 新設（POSIX `os.name != "nt"` のみ `st_mode & 0o111` 確認）・`tools/aico.bat` 維持・`tools/aico.sh` 自動削除・`tools/` 配下独自ファイル保護・`--dry-run` 非変更（変更予定時のみ `changed_files` に `"tools/aico"` と `"tools/aico.sh"` 計上）・同版再実行冪等性（`changed_files` に `tools/` 変更なし）・実行中自己削除（`tools/aico.sh update`、Windows 実行時は Git Bash 明示解決ヘルパーで起動し `System32\bash.exe` 誤検出を回避）。
   - エッジケース：`tools/aico.sh` が有効／破損シンボリックリンク（リンクのみ削除・リンク先保護）、`tools/aico.sh` が非リンクディレクトリ（`UpgradeError` 停止）、`tools/aico` が既存シンボリックリンク（リンク先内容が新 `w_text` と偶発的に一致するケースおよび破損リンクを含む）で `--dry-run` 時に論理パス `"tools/aico"`（リンク先ではなく）が計上され本実行で実ファイルへ置換後に `aico.sh` が削除されること、CRLF 汚染された `template/tools/aico` の LF 正規化。
3. **ガイド・規約・整合（`tests/test_user_guide.py`・`doctor.py --strict`）**：
   - `.gitattributes` に `tools/aico text eol=lf`・`template/tools/aico text eol=lf` が含まれること、`01.getting-started.md` に `tools/aico text eol=lf` が含まれること、`template/tools/aico` が LF かつ Git インデックスモード（`git ls-files --stage template/tools/aico` が `100755`、全 OS 共通検証）および POSIX 環境で `st_mode & 0o111` を満たし、`template/tools/aico.sh` が不在であること。
   - `docs/04.user-guide/` と `template/management/01.manual/` の完全一致、ハイフン箇条書き・ソフトブレーク・`template/AGENTS.md` 40 行以内、および `tools/aico.sh` 残存ゼロ検証（`README.md`・`template/AGENTS.md`・`docs/02.policy/07.script-policy.md`・`docs/03.spec/01.directory-and-naming.md`・`docs/03.spec/07.scripts.md`・`docs/04.user-guide/`・`template/management/01.manual/` は `tools/aico.sh` 残存ゼロ、旧 `tools/aico.sh` 削除仕様を記載する `docs/03.spec/08.adoption-and-migration.md` はコマンド実行例 `tools/aico.sh <機能名>`［`init`・`update`・`doctor`・`sync_agents` 等］の残存ゼロ）。

### 検証対象環境

- **Linux（ローカル開発環境）**：`python3 -m unittest discover -s tests -v` 全件通過、`uv run management/scripts/doctor.py --strict --json`（`OK / WARN=0 / ERROR=0`）。
- **Windows 11 検証 VM（`ssh win11`）**：管理者権限および通常ユーザー権限（`gsudo -i Medium`）双方で `uv run -m unittest discover -s tests -v` を実行し、あわせて Git Bash 非 `uv` 環境で新 `template/tools/aico` が WindowsApps スタブを回避して `py -3` で起動できることを実機確認する（検証後は一時ファイルと検証リポジトリを元のクリーン状態へ戻す）。
- **未確認環境**：PowerShell 7（`pwsh`）・macOS は未確認環境として記録する。

## 判断ログ

- **旧 `tools/aico.sh` 削除の実装場所**：版別マイグレーション（`installer/migrations/`）ではなく `installer/upgrade.py` の Step 2d に配置する。理由：過去の廃止ファイル（`aico-markdown-write` 等）と同様にバージョン境界へ依存せず複数版跨ぎ・再実行でも冪等に処理でき、`schema_version: 1` を維持できるため。
- **`template/tools/aico` のプローブ条件**：`sys.version_info >= (3, 11)` を `</dev/null >/dev/null 2>&1` 付きで検証する。理由：WindowsApps スタブ（`RC=49`）だけでなく Python 2 や 3.10 以下の古い `python3` も回避して 3.11+ の `py -3` / `python` へフォールバックでき、エラー文言（`Python 3.11+`）とも整合するため。
- **AIco 本体 `.gitattributes` の 2 行追加**：`tools/aico text eol=lf` に加え `template/tools/aico text eol=lf` を追加する。理由：スラッシュ付きパターン `tools/aico` は `template/tools/aico` に一致しないため、AIco 本体リポジトリを Windows（`core.autocrlf=true`）でチェックアウトした際に配布原本が CRLF 化されるのを防ぐため（導入先向け推奨例は `tools/aico text eol=lf` のみ記載）。
- **本体 `AGENTS.md`（マーカー外）および `management/05.runbooks/` の更新タイミング**：本チケット対象外とし、次版リリース（`v0.5.0` 等）の自己適用完了後に統合ブランチ `main` 上で改訂する。理由：① Runbook は統合ブランチ更新責務であり作業ブランチで更新すべきでないこと、② 自己適用実行時（Step 4.1）はルート直下にまだ旧 `tools/aico.sh` しかないため、事前改訂するとリリース手順と実態が乖離するため。
- **`template/tools/aico` の POSIX `sh` 互換化**：`#!/usr/bin/env sh`・`set -eu`・`dirname "$0"` を採用し、`pipefail`・`BASH_SOURCE[0]` を排除する。理由：パイプライン処理がなく（`pipefail` 不要）、`exec` 起動で `source` 実行を想定しないため `$0` で十分であり、`gradlew` / `mvnw` と同様に `/bin/sh`・`dash`・Git Bash のいずれでも動作させられるため。
- **Windows 自動テストでの権限検査と `bash` 解決方針**：NTFS 上の `st_mode & 0o111` 実行ビット検証は POSIX（`os.name != "nt"`）に限定し、`template/tools/aico` の実行権限は全 OS 共通で Git インデックスモード（`git ls-files --stage` の `100755`）で検証する。また Windows テストから POSIX ラッパーを起動する際は `git --exec-path` 等から Git Bash を明示解決し、`C:\Windows\System32\bash.exe`（WSL）誤検出を防止する。
