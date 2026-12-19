---
id: 20261219-021629-ticket-manage-root-gitattributes-and-wrapper-eol
title: ルート .gitattributes の AIco マーカー管理とラッパー改行コード検証を導入する
status: done
created: 2026-12-19 02:16:29
updated: 2026-12-19 03:19:34
phase: closing
phase_status: done
branch: feature/20261219-021629-ticket-manage-root-gitattributes-and-wrapper-eol
parent: null
children: []
discussions:
  - 20261219-005617-discussion-gitattributes-and-wrapper-eol-policy
adrs: []
---

# ルート .gitattributes の AIco マーカー管理とラッパー改行コード検証を導入する

## 概要

[tools/aico 移行に伴う導入先 .gitattributes 管理と改行コード保護方針の検討](../../../02.discussions/20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md) の結論（案 4B）に基づき、導入先リポジトリのルート `.gitattributes` に対する AIco マーカー管理（`# AICO:BEGIN` 〜 `# AICO:END` 内に `/tools/aico text eol=lf`・`/tools/aico.bat text eol=crlf` を配置）と、実行 OS・`core.autocrlf` に依存しない `doctor.py` 一律検証を配布原本・インストーラー／アップグレード・仕様書／ガイド・自動テストへ実装する。  
なお、AIco 本体ルート直下の運営領域（本体ルート `.gitattributes` へのマーカー適用・`management/scripts/`・`management/01.manual/` 等）は配布原本分離規約に従い手作業で改造せず、次版リリース時の自己適用（`update --source .`）へ委ねる。

## AC（受け入れ条件）

- [x] 配布原本 `template/.gitattributes`（UTF-8 BOM なし・LF、`# AICO:BEGIN` / `/tools/aico text eol=lf` / `/tools/aico.bat text eol=crlf` / `# AICO:END`）が整備され、`installer/install.py`（未存在時は新規作成、既存あり＋マーカーなし時はマーカー外を保持して末尾追記、既に `# AICO:BEGIN` がある場合は既存導入済みエラー）および `installer/upgrade.py`（未存在時は新規作成、既存あり＋マーカーなし時は末尾追記、正常マーカーあり時はマーカー内のみ置換・差分なし時スキップ・`--dry-run` 時は予定計上のみで実ファイル非変更）が実装され、双方ともマーカー破損・シンボリックリンク・非ファイル衝突時は書き込み前に fail-closed 停止すること
- [x] `template/management/scripts/doctor.py` が実行 OS や `core.autocrlf` に依存しない一律判定として、(a) `git check-attr -z text eol` による `tools/aico`（`eol=lf` かつ `text != unset`）・`tools/aico.bat`（`eol=crlf` かつ `text != unset`）の実効属性検証（未設定／不一致／`binary`・`-text` 上書き時は `WARN`）、(b) `git ls-files --eol` による追跡済み `tools/aico` の `i/crlf` 検知（`WARN`）、(c) `tools/aico` 実体の CR/CRLF・BOM 検知（`ERROR`）および `tools/aico.bat` 実体の単独 LF・BOM 検知（`WARN`）、(d) ルート `.gitattributes` の `# AICO:` マーカー破損検知（`ERROR`）と具体的修復案内を備えること
- [x] `template/AGENTS.md`・`docs/03.spec/{01,07,08}`・`docs/04.user-guide/` および完全一致同期先の `template/management/01.manual/` に、ルート `.gitattributes` のマーカー管理仕様（マーカー内：AIco 由来領域／マーカー外：プロジェクト固有領域）および `doctor.py` の新規検証項目が整合して記載されていること
- [x] `tests/` にルート `.gitattributes` の新規作成・既存末尾追記・マーカー内置換・後続ルール上書きに対する `doctor` 検知・破損マーカー／シンボリックリンクの fail-closed・`--dry-run` 非変更・`i/crlf`／実体 CRLF・BOM 検知を含む自動テストが整備され、Linux および Windows 11 検証環境（管理者・通常ユーザー権限）で自動テスト全件および `doctor --strict` が通過すること

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー／アップグレード（`installer/`）・仕様書／ユーザーガイド（`docs/`）・自動テスト（`tests/`）の設計・実装・クロスプラットフォーム検証（AIco 本体ルート直下の運営領域はリリース前自己適用へ委ねる）
- **未決事項**：解消済み（`plan.md` にて `doctor.py` カテゴリ配置・既存 `.gitattributes` の BOM/CRLF 方針・`template/AGENTS.md` 保護表記を確定済み）
- **着手合意**：合意済み（2026-12-19、ユーザー一括承認）

## 現在地

- **状況**：完了（`done / closing / done`）
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：`main` ブランチへマージ・ローカル作業ブランチ削除・一覧再生成後に `v0.5.1`（PATCH）リリース手順を実施する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/03.spec/01.directory-and-naming.md` |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/03.spec/08.adoption-and-migration.md` |
| `M` | `docs/04.user-guide/01.getting-started.md` |
| `M` | `docs/04.user-guide/04.user-guide.md` |
| `M` | `installer/install.py` |
| `M` | `installer/upgrade.py` |
| `A` | `template/.gitattributes` |
| `M` | `template/AGENTS.md` |
| `M` | `template/management/01.manual/01.getting-started.md` |
| `M` | `template/management/01.manual/04.user-guide.md` |
| `M` | `template/management/scripts/_lib/markers.py` |
| `M` | `template/management/scripts/doctor.py` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lib.py` |
| `M` | `tests/test_lifecycle.py` |
| `M` | `tests/test_user_guide.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：全 4 項目の AC を満たすことを確認済み（Linux：`python3 -m unittest discover -s tests -v` **95/95 OK**［`76.208s`］、`uv run -m unittest discover -s tests -v` **95/95 OK**［`68.426s`］、`diff -ru docs/04.user-guide template/management/01.manual` 差分 0、`tools/aico doctor --strict --json` **`OK=9 / WARN=0 / ERROR=0`**；Windows 11 検証環境：管理者権限 `uv run -m unittest` **95/95 OK**［`431.800s`］、通常ユーザー権限 `gsudo -i Medium uv run -m unittest` **95/95 OK (`skipped=24`)**［`426.679s`、全スキップ `WinError 1314` のみ］；独立初回レビュー指摘 3 件登録→3 件採用修正→独立再レビュー 3 件解消・差し戻し 0・新規指摘 0）。
- **未検証項目と人の判断結果**：`macOS` 実機および `PowerShell 7` 実機は検証環境非保有のため未確認（変更範囲の `POSIX sh`・PowerShell 影響はリリースノートへ未確認環境として明記する方針で事前一括承認済み）。
- **プロジェクト側設計書・仕様書の更新確認**：[01.directory-and-naming.md](../../../../docs/03.spec/01.directory-and-naming.md)・[07.scripts.md](../../../../docs/03.spec/07.scripts.md)・[08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md)・`docs/04.user-guide/{01,04}.md`（および `template/management/01.manual/` 完全一致同期）・`template/AGENTS.md` を更新済み。
- **ADR の要否判断**：不要（[議事録](../../../02.discussions/20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md) で案 4B を合意済みであり、既存 `AGENTS.md` マーカー管理と `doctor.py` 検査機構の延長上にある実装のため）。
- **関連記録への導線確認**：議事録（`20261219-005617-discussion-gitattributes-and-wrapper-eol-policy`）・関連チケット（`20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint`）・関連仕様との双方向リンクおよび `doctor --strict` リンク整合検査を通過済み。

## 親子チケット・関連

- 関連議事録：[20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md](../../../02.discussions/20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md)
- 関連チケット：[20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint](../20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint/index.md)
- 関連仕様：[07.scripts.md](../../../../docs/03.spec/07.scripts.md)
- 関連仕様：[08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md)
