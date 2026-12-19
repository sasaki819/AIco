---
id: 20261219-005617-discussion-gitattributes-and-wrapper-eol-policy
title: tools/aico 移行に伴う導入先 .gitattributes 管理と改行コード保護方針の検討
status: done
created: 2026-12-19 00:56:17
updated: 2026-12-19 02:16:51
tickets:
  - 20261219-021629-ticket-manage-root-gitattributes-and-wrapper-eol
adrs: []
---

# tools/aico 移行に伴う導入先 .gitattributes 管理と改行コード保護方針の検討

## 概要

AIco `v0.5.0` で `tools/aico.sh` を拡張子なしの `tools/aico` へ変更したことに伴い、導入先プロジェクトでのアップグレード／新規導入時における `.gitattributes` 管理および `tools/aico`（LF）・`tools/aico.bat`（CRLF）の改行コード保護方針を検討した。  
検討の結果、**案 4B（ルート `.gitattributes` の `# AICO:BEGIN`〜`# AICO:END` マーカー管理 ＋ OS・`core.autocrlf` 非依存の一律 `doctor` 検証・最小スコープ `/tools/aico`・`/tools/aico.bat`）** を採用し、実装チケット [20261219-021629-ticket-manage-root-gitattributes-and-wrapper-eol](../04.tickets/archived/20261219-021629-ticket-manage-root-gitattributes-and-wrapper-eol/index.md) を起票する結論に至った。

## 背景

`v0.5.0` では導入先 `.gitattributes` の自動作成・更新は行わず、`01.getting-started.md` および `CHANGELOG.md` で手動追記を推奨している。  
旧 `tools/aico.sh` は多くの導入先プロジェクトの `*.sh text eol=lf` ルールに一致していたが、拡張子なしの `tools/aico` は一致しないため、Windows（`core.autocrlf=true`）環境でのチェックアウト時に CRLF 化して POSIX `sh`（Git Bash や共有後の Linux/macOS 環境）で起動不能になるリスクが顕在化しやすい。

## 確認した事実と仮説

### 確認した事実

- **現行インストーラー・アップグレードの挙動**：`installer/install.py` および `installer/upgrade.py` は、`tools/aico` を LF 改行・実行権限付きで、`tools/aico.bat` を CRLF 改行で原子的に書き出す（`TEXT_LF_NAMES` には `.gitignore` と `.gitattributes` が含まれる）が、導入先ルート `.gitattributes` および `tools/.gitattributes` の生成・編集は行わない。
- **現行 `doctor.py` の検査範囲**：`template/management/scripts/doctor.py` は `management/` 配下の Markdown や `.agents/skills/` の UTF-8/LF 検査（`check_utf8_lf`）を行う一方、`tools/aico` の実体改行コードや Git の `eol` 属性（`git check-attr`）は検査していない。
- **先例となる設計パターン**：
  - `v0.2.2`（[20261202-003657-ticket-prevent-scripts-pycache-pollution](../04.tickets/archived/20261202-003657-ticket-prevent-scripts-pycache-pollution/index.md)）では、導入先ルート `.gitignore` を汚さない設計として `<管理ルート>/scripts/.gitignore` を配布し、`doctor.py` で追跡済みキャッシュを検知する方針を採用した。
  - ルート `AGENTS.md` では、既存ファイル内に `<!-- AICO:BEGIN -->` 〜 `<!-- AICO:END -->` マーカー領域を設けてプロジェクト固有記述と共存させる方式を採用している。
- **Git `.gitattributes` の解決仕様と実測確認**：`gitattributes(5)` の仕様上、サブディレクトリ配下の `.gitattributes`（例：`tools/.gitattributes`）はルート `.gitattributes` より常に高優先となり、同一ファイル内では後の行が前の行を上書きする。また `git check-attr eol text -- tools/aico tools/aico.bat` で実効属性を一括照会できる。実機 `git check-attr` でも、ルート `.gitattributes` に `* text=auto` が先行していても後続の `/tools/aico text eol=lf`・`/tools/aico.bat text eol=crlf` がルート直下 2 ファイルのみへ厳密適用され、`packages/sub/tools/aico` 等の別階層へ波及しないことを確認した。

### 仮説・検討ポイント

- `tools/` は導入先独自スクリプトと同居し得る共有ディレクトリのため、仮に `tools/.gitattributes` を配布する場合は既存の `tools/.gitattributes` との衝突／共存（マーカー管理等）を考慮する必要がある。
- Windows 混在チームでは `tools/aico` だけでなく `<管理ルート>/` 配下（`.md`・`.json`・`.py`）や `.agents/skills/` の CRLF 化も `doctor.py` エラー要因となるため、保護スコープを `tools/aico`（＋`tools/aico.bat`）限定にするか AIco 管理領域全般へ広げるかも論点となる。

## 議論・合意事項と理由

### 議論（選択肢比較）

| 案 | 方式 | 主な利点 | 主な課題・懸念 |
| :--- | :--- | :--- | :--- |
| **案 1** | ルート `.gitattributes` のマーカー管理（`# AICO:BEGIN` 〜 `# AICO:END`） | ・`AGENTS.md` と同じ共存モデル<br>・1 箇所集約で `<管理ルート>/` 配下も併記可能 | ・ルート設定ファイルへ自動介入する<br>・末尾以外に置かれると後続ルールで上書きされ得る |
| **案 2** | `tools/.gitattributes` 配布／マーカー管理 | ・ルート `.gitattributes` に非介入<br>・`scripts/.gitignore` 先例と一貫し、ルートより高優先で `tools/aico`・`tools/aico.bat` に完全限定 | ・既存 `tools/.gitattributes` との共存設計が必要<br>・設定ファイルが分散し、`<管理ルート>/` 配下は別扱い |
| **案 3** | `doctor.py` による実体改行＋`git check-attr` 検知のみ（自動編集なし） | ・非侵襲で既存リポジトリ設定を変更しない<br>・どの配置方式でも `git check-attr` で解消判定でき、`update` 時 `doctor` で即時案内 | ・初回は導入先での手動追記が必要<br>・Linux 単一環境での `WARN` ノイズや `--strict` 影響の配慮が必要 |
| **案 4** | ハイブリッド（自動配置［案 1 または案 2］＋ `doctor.py` 検証［案 3］） | ・新規導入・アップデートで手作業なく保護<br>・削除・上書きドリフトも `doctor` で検知可能 | ・配置処理と診断処理の双方の保守・テストが必要 |

### 合意事項と理由

#### 合意 1：`doctor.py` は実行 OS・`core.autocrlf` に依存せず全環境一律で判定する

- **採用理由**：実行者のローカル設定（Linux や `core.autocrlf=false`）とチームメンバー・CI・将来の利用環境の条件は一致しないため、ローカル環境ごとに合否や警告を変えると他環境で壊れる構成を見逃す。
- 共有資産（`.gitattributes` の実効属性・Git インデックス状態・実体改行）を一律で検査し、自動配置と組み合わせることで、Linux 専用チームでも手作業ゼロで `doctor --strict` が通り、Windows 混在チームも見逃しなく保護できる（実体 CRLF 検出時の補足メッセージに限り `core.autocrlf` の可能性に言及してよい）。

#### 合意 2：案 4B（ルート `.gitattributes` の `# AICO:BEGIN` 〜 `# AICO:END` マーカー管理）を採用する

- **採用理由**：案 4A（`tools/.gitattributes`）は配下フォルダへドットファイルが分散し設定の見通しと保守性が下がるため不採用とし、`AGENTS.md` で実績のあるルート直下マーカー管理（`# AICO:BEGIN` 〜 `# AICO:END`）を採用する。
- **管理ブロック（最小スコープ）**：先頭 `/` アンカーによりルート直下 2 ファイルのみに厳密一致させる。

```gitattributes
# AICO:BEGIN
/tools/aico text eol=lf
/tools/aico.bat text eol=crlf
# AICO:END
```

- **配置・更新・安全要件**：未存在時は新規作成、既存あり（マーカーなし）時は既存内容を保持して末尾へ追記、更新時はマーカー内のみ置換（差分なしなら書換スキップ、`--dry-run` 対応）、マーカー破損・シンボリックリンク・非ファイル衝突時は書き込み前に fail-closed 停止とする。`# AICO:END` 以降で後続ルールに上書きされた場合も `doctor.py` の `git check-attr` で検知できる。

#### 合意 3：最小スコープおよび `doctor.py` の一律検査項目

- 自動管理スコープは `tools/aico`・`tools/aico.bat` のみに限定する（`<管理ルート>/`・`.agents/` 配下の `*.md` 等はプロジェクト方針・添付物への影響を考慮し、引き続き `01.getting-started.md` の推奨例で案内する）。
- `doctor.py` は以下を一律検査する。
  - `git check-attr -z eol` による `tools/aico`（`lf`）・`tools/aico.bat`（`crlf`）の実効属性検証（未設定／不一致時は `WARN`）
  - `git ls-files --eol` による追跡済み `tools/aico` の `i/crlf` 検知（`WARN`）
  - `tools/aico` 実体の CR/CRLF・BOM 検知（`ERROR`）および `tools/aico.bat` 実体の単独 LF・BOM 検知（`WARN`）
  - ルート `.gitattributes` の `# AICO:` マーカー破損検知（`ERROR`）

## 未決事項

- 実装詳細（`doctor.py` 内の検査カテゴリ配置、既存ルート `.gitattributes` が CRLF／BOM 付きの場合の正規化・エラー方針、`template/AGENTS.md` 保護対象表記の文言、AIco 本体ルート `.gitattributes` へのリリース時自己適用確認）は起票チケットの計画フェーズ（`aico-ticket-plan`）へ引き継ぐ。

## 関連

- 先行議事録：[20261216-225552-discussion-unified-cli-entrypoint.md](20261216-225552-discussion-unified-cli-entrypoint.md)
- 関連チケット：[20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint](../04.tickets/archived/20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint/index.md)
- 先例チケット（`scripts/.gitignore` 配布）：[20261202-003657-ticket-prevent-scripts-pycache-pollution](../04.tickets/archived/20261202-003657-ticket-prevent-scripts-pycache-pollution/index.md)
- 起票チケット：[20261219-021629-ticket-manage-root-gitattributes-and-wrapper-eol](../04.tickets/archived/20261219-021629-ticket-manage-root-gitattributes-and-wrapper-eol/index.md)
- 関連仕様：[08.adoption-and-migration.md](../../docs/03.spec/08.adoption-and-migration.md)
- 関連ガイド：[01.getting-started.md](../../docs/04.user-guide/01.getting-started.md)
