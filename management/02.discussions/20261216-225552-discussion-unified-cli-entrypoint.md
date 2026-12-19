---
id: 20261216-225552-discussion-unified-cli-entrypoint
title: OS共通の単一エントリポイント化と既存ラッパー移行方針の検討
status: done
created: 2026-12-16 22:55:52
updated: 2026-12-17 02:59:43
tickets:
  - 20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint
adrs: []
---

# OS共通の単一エントリポイント化と既存ラッパー移行方針の検討

## 概要

`tools/aico.sh` と `tools/aico.bat` の OS 別二重ラッパーに起因するコマンド案内の分断（Linux 表記中心で Windows での読み替えが必要な課題）を解消するため、OS 共通のコマンド表記・既存ラッパー移行方針・影響範囲を検討し、Windows 11 実機検証を実施した。  
実機検証で PowerShell 5.1（管理者／通常ユーザー）・`cmd.exe`・Git Bash の成立を確認できたため、**案 E（`tools/aico` + `tools/aico.bat` の gradlew / mvnw 方式）**・**`tools/aico.sh` の即時切替（`upgrade.py` で自動削除）**・**Git Bash 非 `uv` 時の `py -3` フォールバック補強**を採用する結論に至った。

## 背景

現行の AIco では、人間向けコマンド入口が Linux/macOS 用の `tools/aico.sh` と Windows 用の `tools/aico.bat` に分かれている。  
その結果、`README.md`・ユーザーガイド・チートシート・FAQ・`doctor.py` の修復案内・`_launcher.py` の使い方表示などが `tools/aico.sh` 中心の表記となり、Windows 利用者へ都度 `tools\aico.bat` への読み替えを強いている。  
OS 差分の少ない統一的なコマンド案内と、既存導入先からの無理のない移行方針を整理することを目的とする。

## 確認した事実と仮説

### 確認した事実

- **現行ラッパーの責務と構造**：
  - `template/tools/aico.sh`（bash・LF・実行権限付与）と `template/tools/aico.bat`（cmd.exe・CRLF・自己更新耐性の丸括弧ブロック）が、① ランタイム解決（`uv run` 優先、`python3`/`py -3`/`python` フォールバック）、② 環境変数設定（`PYTHONUTF8=1`・`PYTHONIOENCODING=utf-8`・`PYTHONDONTWRITEBYTECODE=1`）、③ 管理ルート解決（`AICO_DEFAULT_MANAGEMENT_ROOT` / `AICO_MANAGEMENT_ROOT`）、④ 引数転送・終了コード伝達のみを担い、共通処理は `management/scripts/_launcher.py` へ集約されている。
  - `installer/install.py` と `installer/upgrade.py` は、`--management-root` 指定時に `_rewrite_wrapper_root(..., is_bat=...)` で両ラッパーの既定値を書き換え、`.gitattributes` は `*.sh text eol=lf` と `*.bat text eol=crlf` の改行管理を行っている。
- **AI スキル側との比較**：
  - `template/.agents/skills/aico-*/` および `template/management/templates/` に `tools/aico.{sh,bat}` への参照は 0 件である。
  - 全 21 スキルと初回導入手順（`uv run --refresh https://.../installer/install.py`）は既に `uv run <パス>` を標準起動方式としている。
- **コマンド表記の偏りと影響箇所の実測**：
  - `template/management/scripts/doctor.py`（15 箇所）・`_launcher.py`（3 箇所）・`update.py`（1 箇所）の案内・修復メッセージは、Windows 上でも `tools/aico.sh ...` 表記を固定出力する箇所が大半を占める。
  - `docs/04.user-guide/` および同期先の `template/management/01.manual/` 全体で各 36 箇所、`README.md` で 2 箇所、`docs/02.policy/`・`docs/03.spec/` で計 43 箇所、`installer/{install,upgrade}.py` で計 12 箇所、`tests/` で計 13 箇所、`AGENTS.md`・`template/AGENTS.md` で計 3 箇所、AIco 本体の Runbook（`release-version`・`review-worker-models`）で計 16 箇所の参照が存在する。
- **規約・Git 設定上の事実**：
  - 拡張子なしの `tools/aico` は既存の `.gitattributes` ルール（`*.sh text eol=lf`）に一致しないため、`tools/aico text eol=lf` の明示追加が必須である（未指定時は Windows の `core.autocrlf=true` 環境で CRLF 化し、Linux / macOS の bash で起動不能になり得る）。
  - `template/AGENTS.md` 等の保護対象表記 `tools/aico.*` は拡張子なしの `tools/aico` に一致しないため、`tools/aico`・`tools/aico.bat`（または `tools/aico*`）へ明確化する必要がある。
  - Linux / macOS の bash / zsh では、実行権限を持つファイルが `tools/aico` のみ（`tools/aico.bat` は非実行権限）であればコマンド位置の Tab 補完が一意に決まるが、`tools/aico.sh`（実行権限あり）が残存すると補完候補が曖昧になる。

#### Windows 11 検証環境（`win11`）での実測結果

検証環境：Windows 11（PowerShell `5.1.26100.10248`、`PATHEXT=.COM;.EXE;.BAT;.CMD;.VBS;.VBE;.JS;.JSE;.WSF;.WSH;.MSC;.CPL`、Git Bash `C:\Program Files\Git\bin\bash.exe`、Python `3.15.2`、`uv`、`gsudo`）。一時 clone 先（`%TEMP%\aico-win-verify`）へ `tools/aico`（LF）と `tools/aico.bat` のみ配置して検証し、終了後に一時環境を完全削除した。

| 対象シェル・条件 | 検証内容 | 実測結果 |
| :--- | :--- | :--- |
| **PowerShell 5.1（管理者）** | `Get-Command`（`tools/aico`・`tools\aico`・`./tools/aico`・`.\tools\aico`） | すべて `RC=0`。`aico.bat`（1 位）→ 拡張子なし `aico`（2 位）の順で解決 |
| **PowerShell 5.1（管理者）** | 上記 4 形式での `doctor --json`、`--help`、空白含む引数、`init --tools "claude,codex" --dry-run --json` | すべて `RC=0`。ダイアログ等は出ず `aico.bat` 経由で正常実行（`doctor` は `OK=9 / WARN=0 / ERROR=0`） |
| **PowerShell 5.1（管理者）** | `TabExpansion2`（`tools/ai`・`tools\ai`） | `.\tools\aico` と `.\tools\aico.bat` の 2 候補を返却 |
| **PowerShell 5.1（通常ユーザー：`gsudo -i Medium`）** | `Get-Command 'tools/aico' -All` および `tools/aico doctor --json` | 管理者と同じく `aico.bat` が 1 位で解決し、ダイアログ等なく `aico.bat` 経由で Python 実行に到達（※検証用 temp clone が管理者所有のため Git `safe.directory` 由来エラーのみ発生） |
| **PowerShell 5.1（`uv` なし PATH）** | `tools/aico doctor --json` | `RC=0`。`py -3` フォールバック経由で正常動作（`WARN=1`：`uv` 未導入のみ） |
| **`cmd.exe`** | `tools\aico doctor --json`・空白含む引数 | `RC=0`（`OK=9 / WARN=0 / ERROR=0`） |
| **`cmd.exe`** | `tools/aico doctor --json`（スラッシュ `/` 指定） | 想定どおり `RC=1`（`'tools' は、内部コマンドまたは外部コマンド...として認識されていません。`） |
| **Git Bash（LF）** | `tools/aico doctor --json`・`./tools/aico doctor --json`・空白含む引数 | すべて `RC=0`（`OK=9 / WARN=0 / ERROR=0`） |
| **Git Bash（自己削除）** | `exec` 実行中に起動元 `tools/aico_selfdel.sh` 自身を Python から削除 | `RC=0`、`DELETED_OK True`、実行後にファイル不存在を確認（`tools/aico.sh update` 時の自己削除安全性を実証） |
| **Git Bash（`uv` なし PATH）** | `tools/aico doctor --json` | **`RC=49` で失敗**。現行 `aico.sh` が `command -v python3` で WindowsApps の Microsoft Store スタブ `python3.exe` を掴み、`py -3` へフォールバックできない問題を検知 |

### 残る未確認事項（仮説・制約）

- **PowerShell 7（`pwsh.exe`）**：`win11` 検証 VM に未インストールのため実機未確認である（Windows の `PATHEXT` 解決仕様上は PowerShell 5.1 と同様に `.bat` 優先となる想定だが、未確認環境として明記する）。
- **macOS 実機**：未確認環境として明記する（POSIX bash 環境のため Linux と同等動作の見込み）。

## 議論・合意事項と理由

### 合意 1：OS 共通コマンド表記として案 E（`tools/aico` + `tools/aico.bat`）を採用する

Windows 11 実機検証により PowerShell 5.1（管理者／通常ユーザー）・`cmd.exe`・Git Bash での動作が確認できたため、**案 E（gradlew / mvnw 方式：`tools/aico` + `tools/aico.bat`）** を採用する。

- **採用理由**：
  - コマンドが最短（`tools/aico init`：15 文字）であり、従来（`tools/aico.sh init`）より短く入力しやすい。
  - Linux / macOS / Git Bash / PowerShell で完全に同一の `tools/aico <機能名>` がそのまま動作し、`cmd.exe` のみ `tools\aico` への 1 箇所注記で済む。
  - ラッパー内の `uv` → Python 自動フォールバックをそのまま維持でき、`uv` 未導入環境でのコマンド読み替えが不要になる（軸 2 を同時解決）。
  - Windows 側の実体 `tools/aico.bat` はファイル名無変更のため、既存 Windows 利用者への破壊的影響がない。

#### 検討した選択肢と採否

| 案 | コマンド例 | 採否 | 理由 |
| :--- | :--- | :--- | :--- |
| **案 E**：`tools/aico` + `tools/aico.bat` | `tools/aico init` | **採用** | Windows 11 実機（PowerShell 5.1・`cmd.exe`・Git Bash）で成立を実証。最短コマンド・`uv` 自動フォールバック維持・既存 `aico.bat` 互換 |
| **案 A1**：`tools/aico.py` 単一化 | `uv run tools/aico.py init` | 却下（予備案不要） | `cmd.exe` 含む全シェル一致・二重保守解消の利点がある一方、コマンド長増と `uv` 非導入時の読み替え注記が生じる。案 E が実機検証を通過したため不採用 |
| **案 A2**：ルート直下 `aico.py` | `uv run aico.py init` | 却下 | 導入先プロジェクトルートへのファイル追加による衝突・汚染リスクがある |
| **案 A3**：`management/scripts/aico.py` 直接案内 | `uv run management/scripts/aico.py init` | 却下 | コマンドが長く（38 文字）、カスタム `--management-root` 時にパス読み替えが発生する |
| **案 B**：`uv tool` / `uvx` グローバル CLI 化 | `aico init` | 却下 | 導入先ごとの版固定設計・オフライン／社内ミラー配布と衝突し、事前導入・パッケージ保守コストが増大する |
| **案 D**：現行維持＋文書 OS 併記 | `tools/aico.sh` / `tools\aico.bat` | 却下 | 文書・診断メッセージの冗長化と OS 表記偏りの根本原因が解消しない |

### 合意 2：既存 `tools/aico.sh` は即時切替（`upgrade.py` で自動削除）とする

`tools/aico.sh` の互換シムは残さず、次リリースで `tools/aico` + `tools/aico.bat` の 2 ファイル構成へ即時切替する。

- **採用理由**：
  - `0.y.z` 初期開発フェーズであり、過去の廃止ファイル（旧 `aico-markdown-write` 等）と同様に `upgrade.py` でクリーンに移行し、`CHANGELOG.md` へ破壊的変更と移行手順を明記する運用と整合する。
  - `tools/aico.sh` を残さないことで `tools/` 配下の実行可能ファイルが `tools/aico` のみとなり、Linux / macOS の Tab 補完が一発で決まる。
  - Windows Git Bash 実機テストでも `exec` 中の自己削除が安全に完了することを実証済みである。
- **移行時の安全要件**：
  - `upgrade.py` が削除対象とするのは既知の旧 AIco 管理ファイル `tools/aico.sh` のみとし、`tools/` 配下に存在する導入先独自スクリプトは一切削除しない。
  - `--dry-run` 実行時は `tools/aico` 作成予定および `tools/aico.sh` 削除予定を明示し、実ファイルを変更しない。
  - `install.py` の事前衝突検査は `tools/aico`・`tools/aico.bat` を対象とする。

### 合意 3：表記統一・細部対応および Git Bash 非 `uv` フォールバック補強

- **Git Bash 非 `uv` フォールバック補強（実機検証で見つかった不具合対応）**：`template/tools/aico` では `command -v` の有無だけでなく実行可能確認（例：`python3 -c "" >/dev/null 2>&1`）を行い、WindowsApps の Microsoft Store スタブ `python3.exe` を回避して `py -3` → `python` へフォールバックできるようにする。
- **コマンド表記の統一**：`README.md`・ユーザーガイド／マニュアル（`docs/04.user-guide/`・`template/management/01.manual/`）・ポリシー／仕様書・`doctor.py`・`_launcher.py`・`update.py`・`install.py`・本体 Runbook の標準表記を `tools/aico <機能名>` へ統一する。
- **`cmd.exe` 注記の集約**：`01.getting-started.md`（および `03.cheatsheet.md`）へ「Windows のコマンドプロンプト（`cmd.exe`）では `tools\aico` を使用する（PowerShell・Git Bash では `tools/aico` のまま実行可能）」旨を集約注記し、各コマンド単位の個別読み替え注記を廃止する。
- **`.gitattributes` の補強**：AIco 本体リポジトリの `.gitattributes` および `01.getting-started.md` の推奨例へ `tools/aico text eol=lf` を追加する。
- **保護対象表記の明確化**：`template/AGENTS.md`・`docs/03.spec/01.directory-and-naming.md`・`docs/03.spec/08.adoption-and-migration.md` の `tools/aico.*` 表記を `tools/aico`・`tools/aico.bat`（または `tools/aico*`）へ更新する。
- **AIco 本体への反映手順**：開発時の変更対象は `template/`・`installer/`・`tests/`・`docs/` とし、ルート直下の運営領域（`tools/aico`・`management/01.manual/` 等）はリリース前の自己適用（`update --source .`）で反映する。

### 影響範囲サマリ（実測）

| 区分 | 主な対象ファイル | 変更の性質 |
| :--- | :--- | :--- |
| ラッパー・スクリプト原本 | `template/tools/aico`（`aico.sh` から改名＋非 `uv` `py -3` フォールバック補強）、`template/tools/aico.bat`（維持）、`template/management/scripts/{_launcher,doctor,update}.py` | `aico.sh` → `aico` 改名、Git Bash スタブ回避、ヘルプ・修復・エラー案内の表記統一 |
| インストーラー・移行 | `installer/install.py`、`installer/upgrade.py` | `tools/aico` 配置・管理ルート書換、`upgrade.py` による旧 `tools/aico.sh` 自動削除 |
| 利用者向けガイド・マニュアル | `README.md`、`docs/04.user-guide/`（同期先 `template/management/01.manual/`） | `tools/aico` 表記統一、`cmd.exe` 注記集約、`.gitattributes` 推奨例へ `tools/aico text eol=lf` 追加 |
| ポリシー・仕様書 | `docs/02.policy/07.script-policy.md`、`docs/03.spec/{01,07,08}` | 人用ランチャー仕様・ディレクトリ構成・保護対象・導入／移行仕様の更新 |
| 規約・本体運用 | `template/AGENTS.md`、`AGENTS.md`、`.gitattributes`、本体 Runbook 2 件 | 保護対象表記明確化、`tools/aico text eol=lf` 追加、本体手順更新 |
| 自動テスト | `tests/{helpers,test_daily_scripts,test_lifecycle}.py` | `tools/aico` 実行・カスタム管理ルート・`aico.sh` → `aico` アップグレード削除・`--dry-run` 非変更・独自ファイル保護テスト |
| 影響なし | `template/.agents/skills/aico-*/`、`template/management/templates/` | 既に `uv run <管理ルート>/scripts/...` 参照のため変更不要 |

## 未決事項

- 実装の詳細切り分け（`AGENTS.md` マーカー外および本体 Runbook 2 件の表記更新タイミング等）は起票したチケットの計画フェーズ（`aico-ticket-plan`）へ引き継ぐ。
- PowerShell 7（`pwsh`）および macOS は実機未確認のため、リリース時の未確認環境欄へ明記する。

## 関連

- 関連ポリシー：[07.script-policy.md](../../docs/02.policy/07.script-policy.md)
- 関連仕様：[07.scripts.md](../../docs/03.spec/07.scripts.md)
- 関連仕様：[08.adoption-and-migration.md](../../docs/03.spec/08.adoption-and-migration.md)
- 関連ガイド：[01.getting-started.md](../../docs/04.user-guide/01.getting-started.md)
- 起票チケット：[20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint](../04.tickets/archived/20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint/index.md)
