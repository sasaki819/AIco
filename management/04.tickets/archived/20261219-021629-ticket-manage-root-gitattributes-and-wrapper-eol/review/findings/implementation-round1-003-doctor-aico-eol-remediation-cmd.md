---
id: implementation-round1-003-doctor-aico-eol-remediation-cmd
title: doctor.py の tools/aico CRLF・BOM 修復案内で POSIX sh 起動不能時の代替手段を優先提示する
status: done
created: 2026-12-19 02:58:18
updated: 2026-12-19 03:18:16
severity: minor
reviewer: worker-high
---

# doctor.py の tools/aico CRLF・BOM 修復案内で POSIX sh 起動不能時の代替手段を優先提示する

## 対象

- **対象ファイル**：[doctor.py](../../../../../../template/management/scripts/doctor.py) L520
- **比較基点**：`dd325a7`（作業ツリー差分）

## 指摘内容と根拠

- **指摘内容**：`tools/aico` 実体への CR/CRLF または UTF-8 BOM 混入を `ERROR` 検知した際の修復案内が先頭で `tools/aico update` の実行を指示しているが、該当状態そのものが POSIX `sh` で `tools/aico` を起動不能にする要因であり、Linux・macOS・Git Bash 利用者が最初の案内を実行すると起動に失敗する。
- **根拠**：
  - `doctor.py` L519 のエラー本文では「`POSIX sh` で起動できないおそれがあります」と明示している。
  - 一方、L520 の修復案内は「`tools/aico update` で復旧するか、UTF-8（BOM なし）・LF へ修正して `git add --renormalize tools/aico` を実行してください（Windows の `core.autocrlf=true` 等によるチェックアウト変換が原因の場合があります）」となっており、Windows `cmd.exe` の `tools\aico.bat update` や手動 LF 変換・`git checkout` 復旧より先に `tools/aico update` を提示している。
  - 実体 CRLF や BOM が含まれる状態では `#!/bin/sh` の解釈が失敗するため、復旧コマンドとして機能しない環境がある。
- **推奨対策**：
  - `doctor.py` L520 の修復案内を、環境を問わず復旧できる手段（UTF-8 BOM なし・LF への変換と `git add --renormalize tools/aico`、または Windows `cmd.exe` での `tools\aico.bat update`）を優先提示する文面へ改める。

## 採否判断（人間選別）

- **判定**：採用（`in-progress`、事前承認済みの推奨案採択ルールにより確定）
- **理由**：`tools/aico` に CRLF/BOM が混入した状態では POSIX `sh` が同ラッパーを起動できないため、UTF-8（BOM なし）・LF 変換と `git add --renormalize tools/aico`、および Windows 側の `tools\aico.bat update` を優先提示する方が安全で確実であるため。

## 修正内容

- `template/management/scripts/doctor.py` の `tools/aico` CRLF/BOM 検知時修復案内を、環境非依存の `UTF-8（BOM なし）・LF へ変換して git add --renormalize tools/aico を実行するか、Windows cmd.exe 等では tools\aico.bat update（POSIX sh 環境では BOM/CRLF 混入中に tools/aico 自体を起動できない場合があります）で復旧してください（Windows の core.autocrlf=true 等によるチェックアウト変換が原因の場合があります）` へ改訂した。
- `tests/test_daily_scripts.py`（`test_doctor_root_gitattributes_and_wrapper_eol_checks` Case 6）に先頭修復手段（`UTF-8（BOM なし）・LF へ変換`、`git add --renormalize tools/aico`、`tools\aico.bat update`）の検証を追加した。
- 検証：Linux `python3` / `uv run` 全 95 テストおよび Windows 11 検証環境（管理者／一般ユーザー）全 95 テスト通過。
- 関連コミット：未コミット（作業ツリーにて修正完了）。

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合結果**：
  - `template/management/scripts/doctor.py` L520 の修復案内が、環境非依存の `UTF-8（BOM なし）・LF へ変換して git add --renormalize tools/aico を実行` および Windows `cmd.exe` 等での `tools\aico.bat update` を先頭で優先提示し、POSIX `sh` 環境での `tools/aico` 起動不能注意と `core.autocrlf=true` の可能性を明記する文面へ改訂されていることを実物照合した。
  - 一時模擬リポジトリでの境界プローブ（`tools/aico` への CRLF 混入）で `ERROR` 検知と改訂後修復案内出力を確認した。
  - `tests/test_daily_scripts.py` L2614〜L2619（Case 6）に先頭文言（`startswith("UTF-8（BOM なし）・LF へ変換")`）・`git add --renormalize tools/aico`・`tools\aico.bat update` のアサーションが追加されており、直接実行（`TestDailyScriptsEndToEnd.test_doctor_root_gitattributes_and_wrapper_eol_checks` 等 2 件）で OK（2.005s）を確認した。
- **実行環境**：Linux（Ubuntu / Kernel 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0：境界プローブ・対象単体テスト 2/2 OK、`tools/aico doctor --strict --json` OK=9/WARN=0/ERROR=0）；親セッション実測（修正後）：Linux `python3 -m unittest` 95/95 OK（76.208s）、`uv run -m unittest` 95/95 OK（68.426s）、Windows 11 検証環境（管理者権限 95/95 OK 431.800s、一般ユーザー権限 95/95 OK skipped=24 `WinError 1314` 426.679s）
- **未確認事項**：macOS実機, PowerShell 7実機
