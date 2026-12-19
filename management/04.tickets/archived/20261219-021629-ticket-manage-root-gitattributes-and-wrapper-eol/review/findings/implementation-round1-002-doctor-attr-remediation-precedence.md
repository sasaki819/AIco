---
id: implementation-round1-002-doctor-attr-remediation-precedence
title: doctor.py の Git eol 属性不一致時の修復案内に上位優先属性ファイルの確認を追記する
status: done
created: 2026-12-19 02:58:18
updated: 2026-12-19 03:18:16
severity: minor
reviewer: worker-high
---

# doctor.py の Git eol 属性不一致時の修復案内に上位優先属性ファイルの確認を追記する

## 対象

- **対象ファイル**：[doctor.py](../../../../../../template/management/scripts/doctor.py) L584
- **関連議事録**：[20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md](../../../../../02.discussions/20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md)
- **比較基点**：`dd325a7`（作業ツリー差分）

## 指摘内容と根拠

- **指摘内容**：`git check-attr` で `tools/aico` または `tools/aico.bat` の `eol` 属性不一致・`text=unset` を検出した際の修復案内が、`tools/aico update` の実行とルート `.gitattributes` の `# AICO:END` 以降の確認のみに言及しており、ルートより高優先となるサブディレクトリ `.gitattributes`（例：`tools/.gitattributes`）や `.git/info/attributes`・`core.attributesfile` による上書きに触れていない。
- **根拠**：
  - `gitattributes(5)` の優先順位上、サブディレクトリ `tools/.gitattributes` 等はルート `.gitattributes` より常に高優先となる。
  - 一時模擬リポジトリで `tools/.gitattributes` に `aico text eol=crlf` を配置して実測したところ、`doctor.py --strict --json` は期待どおり `WARN`（`text=set, eol=crlf`）を検出した一方、修復案内は「`tools/aico update` でルート `.gitattributes` の `# AICO:BEGIN`〜`# AICO:END` を配置・更新するか、`.gitattributes` に `'/tools/aico text eol=lf'` を設定してください（`# AICO:END` 以降で `binary` / `-text` / 他ルールにより上書きされていないかも確認してください）」と案内した。
  - この原因では `tools/aico update` を実行しても解消せず、`# AICO:END` 以降だけを確認しても原因に到達できない。
- **推奨対策**：
  - `doctor.py` L584 の修復案内に、`tools/.gitattributes` 等のサブディレクトリ `.gitattributes`・`.git/info/attributes`・`core.attributesfile` による上書き確認を追記する。

## 採否判断（人間選別）

- **判定**：採用（`in-progress`、事前承認済みの推奨案採択ルールにより確定）
- **理由**：`git check-attr` 不一致の原因としてサブディレクトリ `.gitattributes`（`tools/.gitattributes` 等）や `.git/info/attributes`・`core.attributesfile` による上書きがあり得るため、修復案内にこれら上位優先属性ファイルの確認を追記して実運用上の診断精度を高める。

## 修正内容

- `template/management/scripts/doctor.py` の `git check-attr` 不一致時修復案内に `# AICO:END 以降のほか tools/.gitattributes 等のサブディレクトリ .gitattributes・.git/info/attributes・core.attributesfile で binary / -text / 他ルールにより上書きされていないかも確認してください` を追記した。
- `tests/test_daily_scripts.py`（`test_doctor_root_gitattributes_and_wrapper_eol_checks` Case 3）に `remediations` が `tools/.gitattributes`・`.git/info/attributes`・`core.attributesfile` を含む検証を追加した。
- 検証：Linux `python3 -m unittest`（95/95 OK, 76.208s）・`uv run -m unittest`（95/95 OK, 68.426s）・Windows 11 検証環境（管理者 95/95 OK, 431.800s / 一般ユーザー 95/95 OK skipped=24 `WinError 1314`, 426.679s）通過。
- 関連コミット：未コミット（作業ツリーにて修正完了）。

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合結果**：
  - `template/management/scripts/doctor.py` L584 の修復案内に、`# AICO:END` 以降のほか `tools/.gitattributes` 等のサブディレクトリ `.gitattributes`・`.git/info/attributes`・`core.attributesfile` での上書き確認が追記されていることを実物照合した。
  - 一時模擬リポジトリでの境界プローブにより、`tools/.gitattributes` での `aico text eol=crlf` 上書き時およびルート `.gitattributes` での `/tools/aico -text` 上書き時の双方で `WARN` 検知と上位優先属性ファイル 3 種を含む修復案内出力を確認した。
  - `tests/test_daily_scripts.py` L2568〜L2573（Case 3）に `remediations` の 3 種含有アサーションが追加されており、直接実行（`TestDailyScriptsEndToEnd.test_doctor_root_gitattributes_and_wrapper_eol_checks` 等 2 件）で OK（2.005s）を確認した。
- **実行環境**：Linux（Ubuntu / Kernel 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0：境界プローブ・対象単体テスト 2/2 OK、`tools/aico doctor --strict --json` OK=9/WARN=0/ERROR=0）；親セッション実測（修正後）：Linux `python3 -m unittest` 95/95 OK（76.208s）、`uv run -m unittest` 95/95 OK（68.426s）、Windows 11 検証環境（管理者権限 95/95 OK 431.800s、一般ユーザー権限 95/95 OK skipped=24 `WinError 1314` 426.679s）
- **未確認事項**：macOS実機, PowerShell 7実機
