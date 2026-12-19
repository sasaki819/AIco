---
id: implementation-round1-001-spec-check-attr-text-unset
title: 07.scripts.md の git check-attr 記述を実装（text eol / text=unset）と一致させる
status: done
created: 2026-12-19 02:58:15
updated: 2026-12-19 03:18:16
severity: minor
reviewer: worker-high
---

# 07.scripts.md の git check-attr 記述を実装（text eol / text=unset）と一致させる

## 対象

- **対象ファイル**：[07.scripts.md](../../../../../../docs/03.spec/07.scripts.md) L300（参照実装：[doctor.py](../../../../../../template/management/scripts/doctor.py) L556・L577、関連テスト：[test_daily_scripts.py](../../../../../../tests/test_daily_scripts.py)）
- **比較基点**：`dd325a7`（作業ツリー差分）

## 指摘内容と根拠

- **指摘内容**：仕様書 `07.scripts.md` L300 では `doctor.py` の実効属性検査を `` `git check-attr -z eol` による `tools/aico`（`lf`）・`tools/aico.bat`（`crlf`）の実効属性検証 `` と記載しているが、実装では `text` と `eol` の双方を照会し、`text=unset`（`binary` や `-text` による上書き）も `WARN` 対象にしている。
- **根拠**：
  - `template/management/scripts/doctor.py` L556 は `git check-attr -z text eol -- ...` を実行している。
  - 同 L577 は `if actual_eol != want_eol or actual_text == "unset":` で判定し、`/tools/aico binary` のように `eol=lf` が残ったまま `text=unset` へ上書きされるケースを検知する（`test_daily_scripts.py` でも `/tools/aico binary` を `WARN` として検証済み）。
  - 実装側の挙動は仕様より安全で妥当であるため、仕様書記述を実装へ合わせて正確化する方が保守上の誤解を防げる。
- **推奨対策**：
  - `docs/03.spec/07.scripts.md` L300 の検査内容・判定基準を `` `git check-attr -z text eol` による `tools/aico`（`eol=lf` かつ `text != unset`）・`tools/aico.bat`（`eol=crlf` かつ `text != unset`）の実効属性検証（`binary` / `-text` による `text=unset` 上書きを含む） `` へ更新する。
  - チケットの受け入れ条件（`index.md`）および `plan.md` には同旨の `git check-attr -z eol` 表記があるため、必要に応じて補足または更新する。

## 採否判断（人間選別）

- **判定**：採用（`in-progress`、事前承認済みの推奨案採択ルールにより確定）
- **理由**：実装・テスト（`git check-attr -z text eol` による `text=unset` 上書き検知）の方が安全かつ正確であるため、`docs/03.spec/07.scripts.md` の仕様記述を実装へ合わせて正確化する。

## 修正内容

- `docs/03.spec/07.scripts.md`（5 章テーブル「コンテキスト・配置構造」行）の検査内容・判定基準・推奨修復手段を `git check-attr -z text eol`（`eol=lf`/`crlf` かつ `text != unset`、`binary`/`-text` 上書き検知含む）および上位優先属性ファイル確認に合わせて更新した。
- あわせて対象チケットの `index.md`（AC 2 項目）および `plan.md`（合意した仕様）の表記も `git check-attr -z text eol`（`text != unset`）へ揃えた。
- 関連コミット：未コミット（作業ツリーにて修正完了、次段 `aico-review-recheck` で実物照合後にチケットクローズコミットへ統合）。

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合結果**：
  - `docs/03.spec/07.scripts.md` L300（「コンテキスト・配置構造」行）の検査内容・判定基準・推奨修復手段が `git check-attr -z text eol` による `tools/aico`（`eol=lf` かつ `text != unset`）・`tools/aico.bat`（`eol=crlf` かつ `text != unset`）の実効属性検証（`binary` / `-text` による `text=unset` 上書きを含む）および上位優先属性ファイル確認へ更新され、`template/management/scripts/doctor.py` L556・L577 と一致していることを確認した。
  - 対象チケット `index.md` L27（AC 2 項目目）および `plan.md` L18（合意した仕様）も同旨の記述へ統一され、`git grep -n "check-attr"` で旧表記 `check-attr -z eol` の残存がないことを確認した。
  - `diff -ru docs/04.user-guide template/management/01.manual` は終了コード `0`、対象文書の UTF-8（BOM なし）・LF・`- ` 箇条書き統一・公開境界（内部ホスト別名や非公開 URL 非混入）も問題ないことを確認した。
- **実行環境**：Linux（Ubuntu / Kernel 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0：`diff -ru` exit 0、`tools/aico doctor --strict --json` OK=9/WARN=0/ERROR=0）；親セッション実測（修正後）：Linux `python3 -m unittest` 95/95 OK（76.208s）、`uv run -m unittest` 95/95 OK（68.426s）、Windows 11 検証環境（管理者権限 95/95 OK 431.800s、一般ユーザー権限 95/95 OK skipped=24 `WinError 1314` 426.679s）
- **未確認事項**：macOS実機, PowerShell 7実機
