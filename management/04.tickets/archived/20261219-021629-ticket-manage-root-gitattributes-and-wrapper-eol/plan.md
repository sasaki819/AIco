# 作業計画

## 合意した仕様

- **配布原本（`template/.gitattributes`）**：UTF-8（BOM なし）・LF 改行で以下を配置する。先頭 `/` アンカーにより導入先ルート直下の 2 ファイルのみへ厳密一致させる。
  ```gitattributes
  # AICO:BEGIN
  /tools/aico text eol=lf
  /tools/aico.bat text eol=crlf
  # AICO:END
  ```
- **導入・更新時の共存・安全要件（`installer/install.py`・`installer/upgrade.py`）**：
  - 配布元 `template/.gitattributes` の symlink／非ファイル／UTF-8 BOM／デコード不能／ブロック欠損は書き込み前に fail-closed 停止（`RC=1`）する。
  - 導入先ルート `.gitattributes` の symlink／ディレクトリ等非ファイル／UTF-8 BOM／デコード不能／`# AICO:` マーカー破損は書き込み前に fail-closed 停止（`RC=1`、ゼロ書き込み）する。
  - `install.py`：未存在時は新規作成、既存あり（マーカーなし）時はマーカー外を保持して末尾へ `# AICO:BEGIN`〜`# AICO:END` を追記（BOM なし CRLF は LF へ正規化）、既に `# AICO:BEGIN` がある場合は既存導入済みエラーで停止する。`meta["gitattributes_mode"]`（`"created"` / `"appended"`）を記録する。
  - `upgrade.py`（Step 2e）：未存在時は新規作成、既存あり（マーカーなし）時は末尾追記、既存正常マーカーあり時はマーカー内のみ置換（マーカー外を保持、差分なし時スキップ・べき等、`--dry-run` 時は予定計上のみで実ファイル非変更）。
- **`doctor.py` 一律検査（実行 OS・`core.autocrlf` 非依存）**：
  - Category 3（`コンテキスト・配置構造`）：ルート `.gitattributes` の種別／UTF-8（BOM なし）検査（`ERROR`）、`tools/aico` 実体の CR/CRLF・BOM 検知（`ERROR`、UTF-8/LF 変換＋`git add --renormalize`・Windows `tools\aico.bat update` 優先案内・POSIX `sh` 起動不能リスクと `core.autocrlf` 可能性を案内）、`tools/aico.bat` 実体の単独 LF・BOM 検知（`WARN`）、`git check-attr -z text eol` による `tools/aico`（`eol=lf` かつ `text != unset`）・`tools/aico.bat`（`eol=crlf` かつ `text != unset`）実効属性検査（`WARN`、上位優先属性ファイルの確認案内含む）、`git ls-files --eol` による追跡済み `tools/aico` の `i/crlf`・`i/mixed` 検知（`WARN`）。
  - Category 5（`マーカー整合`）：ルート `.gitattributes` の `# AICO:BEGIN` / `# AICO:END` マーカー整合（入れ子・重複・未閉鎖・孤立 END で `ERROR`、マーカー 0 件の独自 `.gitattributes` は正常扱い）。
- **ドキュメント・保護領域整合**：`template/AGENTS.md`（全 30 行維持）・`docs/03.spec/{01,07,08}`・`docs/04.user-guide/`・`template/management/01.manual/` へ上記仕様を整合反映する。
- **対象外**：AIco 本体ルート直下の運営領域（ルート `.gitattributes` へのマーカー適用・`AGENTS.md`・`management/scripts/`・`management/01.manual/` 等）は本作業ブランチで手作業改造せず、次版リリース前自己適用へ委ねる。

## ステップ一覧

- [x] Step 1：`template/.gitattributes` 新設と `installer/install.py`・`installer/upgrade.py` のルート `.gitattributes` マーカー管理実装
- [x] Step 2：`template/management/scripts/_lib/markers.py`・`doctor.py` への `# AICO:` マーカー検査とラッパー EOL／属性検査実装
- [x] Step 3：`template/AGENTS.md`・`docs/03.spec/{01,07,08}`・`docs/04.user-guide/`・`template/management/01.manual/` 更新および一致同期
- [x] Step 4：`tests/{test_lib,test_user_guide,test_daily_scripts,test_lifecycle}.py` の自動テスト拡充
- [x] Step 5：Linux および Windows 11 検証環境（管理者権限・通常ユーザー権限）での全自動テスト・`doctor --strict`・ガイド同期確認

## 検証方針

- Linux 環境：`diff -ru docs/04.user-guide template/management/01.manual` 差分ゼロ、`python3 -m unittest discover -s tests -v` および `uv run -m unittest discover -s tests -v` 全件通過、`tools/aico doctor --strict --json` `OK=9 / WARN=0 / ERROR=0`。
- Windows 11 検証環境：管理者権限 `uv run -m unittest discover -s tests -v` 全件 OK、通常ユーザー権限 `gsudo -i Medium uv run -m unittest discover -s tests -v` 全件実行（既知 `WinError 1314` のみスキップ）、検証後クリーン復元。
- 独立レビュー：`aico-review`（`worker-high`）および指摘採用・修正後の `aico-review-recheck`（`worker-high`）で指摘 0 件／解消確認。

## 判断ログ

- **2026-12-19（`doctor.py` の検査カテゴリ配置）**：`.gitattributes` のファイル種別・UTF-8（BOM なし）・ラッパー実体改行・`git check-attr`・`git ls-files --eol` はファイル配置およびリポジトリ構成の整合性に該当するため Category 3（`コンテキスト・配置構造`）へ配置し、`# AICO:BEGIN`/`# AICO:END` のマーカー対称性・重複・入れ子検査は既存の `AGENTS.md` マーカー検査と揃えて Category 5（`マーカー整合`）へ配置する（二重報告防止のため Category 3 でデコード失敗・BOM を検知したファイルは Category 5 のマーカー検査をスキップする）。
- **2026-12-19（既存ルート `.gitattributes` の CRLF／BOM 扱い）**：UTF-8 BOM が付いた `.gitattributes` は Git が先頭行のパターン（BOM + パターン）を誤解釈する実害があるため、`install.py`・`upgrade.py` とも書き込み前に fail-closed（`RC=1`）で停止し、`doctor.py` でも `ERROR` とする。一方 BOM なしの CRLF 既存 `.gitattributes` は `AGENTS.md`・`TEXT_LF_NAMES` と同様にマーカー外内容を保持したまま LF へ正規化して書き出す。
- **2026-12-19（`template/AGENTS.md` 保護対象表記）**：12 行目の保護対象列挙へ `.gitattributes`（`# AICO:BEGIN`〜`# AICO:END` 内）を追記し、既存の 30 行構成（`tests/test_user_guide.py` の 40 行以内制約）を維持する。
