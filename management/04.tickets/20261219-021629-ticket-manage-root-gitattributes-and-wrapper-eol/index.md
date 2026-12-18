---
id: 20261219-021629-ticket-manage-root-gitattributes-and-wrapper-eol
title: ルート .gitattributes の AIco マーカー管理とラッパー改行コード検証を導入する
status: open
created: 2026-12-19 02:16:29
updated: 2026-12-19 02:17:04
phase: drafting
phase_status: working
branch: feature/20261219-021629-ticket-manage-root-gitattributes-and-wrapper-eol
parent: null
children: []
discussions:
  - 20261219-005617-discussion-gitattributes-and-wrapper-eol-policy
adrs: []
---

# ルート .gitattributes の AIco マーカー管理とラッパー改行コード検証を導入する

## 概要

[tools/aico 移行に伴う導入先 .gitattributes 管理と改行コード保護方針の検討](../../02.discussions/20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md) の結論（案 4B）に基づき、導入先リポジトリのルート `.gitattributes` に対する AIco マーカー管理（`# AICO:BEGIN` 〜 `# AICO:END` 内に `/tools/aico text eol=lf`・`/tools/aico.bat text eol=crlf` を配置）と、実行 OS・`core.autocrlf` に依存しない `doctor.py` 一律検証を配布原本・インストーラー／アップグレード・仕様書／ガイド・自動テストへ実装する。  
なお、AIco 本体ルート直下の運営領域（本体ルート `.gitattributes` へのマーカー適用・`management/scripts/`・`management/01.manual/` 等）は配布原本分離規約に従い手作業で改造せず、次版リリース時の自己適用（`update --source .`）へ委ねる。

## AC（受け入れ条件）

- [ ] 配布原本 `template/.gitattributes`（UTF-8 BOM なし・LF、`# AICO:BEGIN` / `/tools/aico text eol=lf` / `/tools/aico.bat text eol=crlf` / `# AICO:END`）が整備され、`installer/install.py`（未存在時は新規作成、既存あり＋マーカーなし時はマーカー外を保持して末尾追記、既に `# AICO:BEGIN` がある場合は既存導入済みエラー）および `installer/upgrade.py`（未存在時は新規作成、既存あり＋マーカーなし時は末尾追記、正常マーカーあり時はマーカー内のみ置換・差分なし時スキップ・`--dry-run` 時は予定計上のみで実ファイル非変更）が実装され、双方ともマーカー破損・シンボリックリンク・非ファイル衝突時は書き込み前に fail-closed 停止すること
- [ ] `template/management/scripts/doctor.py` が実行 OS や `core.autocrlf` に依存しない一律判定として、(a) `git check-attr -z eol` による `tools/aico`（`lf`）・`tools/aico.bat`（`crlf`）の実効属性検証（未設定／不一致時は `WARN`）、(b) `git ls-files --eol` による追跡済み `tools/aico` の `i/crlf` 検知（`WARN`）、(c) `tools/aico` 実体の CR/CRLF・BOM 検知（`ERROR`）および `tools/aico.bat` 実体の単独 LF・BOM 検知（`WARN`）、(d) ルート `.gitattributes` の `# AICO:` マーカー破損検知（`ERROR`）と具体的修復案内を備えること
- [ ] `template/AGENTS.md`・`docs/03.spec/{01,07,08}`・`docs/04.user-guide/` および完全一致同期先の `template/management/01.manual/` に、ルート `.gitattributes` のマーカー管理仕様（マーカー内：AIco 由来領域／マーカー外：プロジェクト固有領域）および `doctor.py` の新規検証項目が整合して記載されていること
- [ ] `tests/` にルート `.gitattributes` の新規作成・既存末尾追記・マーカー内置換・後続ルール上書きに対する `doctor` 検知・破損マーカー／シンボリックリンクの fail-closed・`--dry-run` 非変更・`i/crlf`／実体 CRLF・BOM 検知を含む自動テストが整備され、Linux および Windows 11 検証環境（管理者・通常ユーザー権限）で自動テスト全件および `doctor --strict` が通過すること

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー／アップグレード（`installer/`）・仕様書／ユーザーガイド（`docs/`）・自動テスト（`tests/`）の設計・実装・クロスプラットフォーム検証（AIco 本体ルート直下の運営領域はリリース前自己適用へ委ねる）
- **未決事項**：`doctor.py` 内での検査カテゴリ配置（Category 3 / 5 の割り振り）、既存ルート `.gitattributes` が CRLF／BOM 付きの場合の正規化・エラー方針、`template/AGENTS.md` 保護対象表記の簡潔な表現（`aico-ticket-plan` で確定する）
- **着手合意**：未合意（`aico-ticket-start` で確認）

## 現在地

- **状況**：起票完了（`open / drafting / working`）
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：起票内容を `main` へコミットし、`aico-ticket-start` で DoR 確定・作業ブランチ作成へ進む

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

変更されたプロジェクト資産はない。

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：
- **未検証項目と人の判断結果**：なし
- **プロジェクト側設計書・仕様書の更新確認**：未確認（不要時は理由を記載する）
- **ADR の要否判断**：未確認（不要時は理由、作成時は相対リンクを記載する）
- **関連記録への導線確認**：未確認

## 親子チケット・関連

- 関連議事録：[20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md](../../02.discussions/20261219-005617-discussion-gitattributes-and-wrapper-eol-policy.md)
- 関連チケット：[20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint](../20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint/index.md)
- 関連仕様：[07.scripts.md](../../../docs/03.spec/07.scripts.md)
- 関連仕様：[08.adoption-and-migration.md](../../../docs/03.spec/08.adoption-and-migration.md)
