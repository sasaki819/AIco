---
id: 20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint
title: 人用ラッパーを tools/aico と tools/aico.bat へ統一し既存 aico.sh から移行する
status: done
created: 2026-12-17 02:59:43
updated: 2026-12-18 02:51:29
phase: closing
phase_status: done
branch: feature/20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint
parent: null
children: []
discussions:
  - 20261216-225552-discussion-unified-cli-entrypoint
adrs: []
---

# 人用ラッパーを tools/aico と tools/aico.bat へ統一し既存 aico.sh から移行する

## 概要

[OS共通の単一エントリポイント化と既存ラッパー移行方針の検討](../../../02.discussions/20261216-225552-discussion-unified-cli-entrypoint.md) の結論に基づき、人用コマンド入口を **案 E（`tools/aico` + `tools/aico.bat` の gradlew / mvnw 方式）** へ統一し、OS 共通のコマンド表記（`tools/aico <機能名>`）と既存 `tools/aico.sh` からの即時切替移行を実装する。  
あわせて Windows 11 実機検証で判明した Git Bash 非 `uv` 環境の WindowsApps `python3.exe` スタブ問題（`RC=49`）を `template/tools/aico` の実行可能確認＋`py -3` フォールバックで解消する。  
なお、AIco 本体ルート直下の運営領域（`tools/aico`・`management/01.manual/`・`management/scripts/` 等）は配布原本分離規約に従い手作業で改造せずリリース前自己適用（`update --source .`）へ委ねる。

## AC（受け入れ条件）

- [x] 配布原本 `template/tools/aico`（旧 `template/tools/aico.sh` から改名・LF・実行権限付与）および `template/tools/aico.bat`（CRLF 維持）が整備され、`template/tools/aico` は `uv` 不在時に実行可能確認を行って WindowsApps の `python3.exe` スタブを回避し `py -3` / `python` へフォールバックできること
- [x] `installer/install.py` が新規導入時に `tools/aico`・`tools/aico.bat` を配置（カスタム `--management-root` 反映・事前衝突検査含む）し、`installer/upgrade.py` が既存導入先へ `tools/aico` を配置しつつ既知の旧 AIco 管理ファイル `tools/aico.sh` のみを自動削除すること（`tools/` 配下の導入先独自ファイルは保護し、`--dry-run` 時は作成・削除予定を明示して実ファイルを変更しないこと）
- [x] 配布スクリプトの案内・修復メッセージ（`template/management/scripts/{_launcher,doctor,update}.py`・`installer/install.py`）およびドキュメント（`README.md`・`docs/02.policy/07.script-policy.md`・`docs/03.spec/{01,07,08}`・`docs/04.user-guide/` および同期先 `template/management/01.manual/`・`template/AGENTS.md`）が `tools/aico <機能名>` 表記へ統一され、`cmd.exe` の `\` 読み替え注記がガイドへ集約され、`template/AGENTS.md` 等の保護対象表記に拡張子なし `tools/aico` が明記されていること
- [x] リポジトリルートの `.gitattributes` および `docs/04.user-guide/01.getting-started.md`（同期先 `template/management/01.manual/01.getting-started.md`）の推奨設定例へ `tools/aico text eol=lf` が追加されていること
- [x] `docs/04.user-guide/` と `template/management/01.manual/` の完全一致が維持され、`tools/aico` 実行・カスタム管理ルート・`aico.sh` → `aico` アップグレード削除・独自ファイル保護・`--dry-run` 非変更を含む自動テスト（`tests/`）が整備されたうえで、Linux および Windows 11 検証環境（管理者・通常ユーザー権限）の自動テスト全件および `doctor.py --strict` が通過すること

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー／アップグレード（`installer/`）・ポリシー／仕様書／ユーザーガイド（`docs/`・`README.md`・`.gitattributes`）・自動テスト（`tests/`）の改修および Linux／Windows 11 検証環境でのテスト検証（ルート直下の AIco 運営領域は手作業改造しない）
- **未決事項**：解消済み（本体 `AGENTS.md` マーカー外および `management/05.runbooks/` 2 件は本チケット対象外とし、次版リリース自己適用後に `main` 上で改訂する方針で `plan.md` 承認済み）
- **着手合意**：合意済み（2026-12-17）

## 現在地

- **状況**：完了確定（`done / closing / done`）
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：作業ブランチの変更をコミットし、`main` へマージ・ローカルブランチ削除・統合後一覧再生成・`origin/main` へ `push` する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `.gitattributes` |
| `M` | `README.md` |
| `M` | `docs/02.policy/07.script-policy.md` |
| `M` | `docs/03.spec/01.directory-and-naming.md` |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/03.spec/08.adoption-and-migration.md` |
| `M` | `docs/04.user-guide/01.getting-started.md` |
| `M` | `docs/04.user-guide/02.tutorial.md` |
| `M` | `docs/04.user-guide/03.cheatsheet.md` |
| `M` | `docs/04.user-guide/04.user-guide.md` |
| `M` | `docs/04.user-guide/05.worker-models.md` |
| `M` | `installer/install.py` |
| `M` | `installer/upgrade.py` |
| `M` | `template/AGENTS.md` |
| `M` | `template/management/01.manual/01.getting-started.md` |
| `M` | `template/management/01.manual/02.tutorial.md` |
| `M` | `template/management/01.manual/03.cheatsheet.md` |
| `M` | `template/management/01.manual/04.user-guide.md` |
| `M` | `template/management/01.manual/05.worker-models.md` |
| `M` | `template/management/scripts/_launcher.py` |
| `M` | `template/management/scripts/doctor.py` |
| `M` | `template/management/scripts/update.py` |
| `R` | `template/tools/aico.sh -> template/tools/aico` |
| `M` | `tests/helpers.py` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lifecycle.py` |
| `M` | `tests/test_user_guide.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：AC 5/5 すべて実装・検証済み（[plan.md](plan.md) Step 1〜8 すべて `- [x]`）。Linux（Ubuntu 7.0.0-48-generic / Python 3.14.4 / `uv` 0.13.8 / Git 2.53.0）で `python3 -m unittest discover -s tests -v` 88/88 OK（70.189s）・`uv run -m unittest discover -s tests -v` 88/88 OK（64.889s）・`diff -ru docs/04.user-guide template/management/01.manual` 差分ゼロ・`doctor.py --strict` `OK=9 / WARN=0 / ERROR=0`。Windows 11（`Windows-11-10.0.26300-SP0` / Python 3.15.2 / `uv` 0.13.10 / Git 2.56.1）で管理者権限 88/88 OK（367.181s）・通常権限 `gsudo -i Medium` 88 件 `OK (skipped=21)`（355.676s、すべて既知 `WinError 1314` シンボリックリンク権限スキップ）・実機 Git Bash 非 `uv` 環境での WindowsApps `python3.exe` スタブ（`RC=49`）回避および実体 `python.exe` フォールバック起動（`RC=0`）を確認済み。計画レビュー指摘 4 件すべて独立再確認で `done`、独立実装レビュー指摘 0 件（[review/index.md](review/index.md)）。
- **未検証項目と人の判断結果**：PowerShell 7（`pwsh`）・macOS 実機実行、および Windows 実機での `py.exe` ランチャー単体起動（`win11` に `py.exe` 非導入のため模擬 `py` テストおよび実機 `python.exe` フォールバックで確認）は未確認環境（2026-12-18 人間承認済み：受け入れて完了とし、次版リリース時の `CHANGELOG.md` 未確認環境欄へ明記する）。なお本体 `AGENTS.md`（マーカー外 L36）および `management/05.runbooks/` 2 件は DoR 合意どおり本チケット対象外とし、次版リリース自己適用後に `main` 上で改訂する。
- **プロジェクト側設計書・仕様書の更新確認**：更新済み（[07.script-policy.md](../../../../docs/02.policy/07.script-policy.md)・[01.directory-and-naming.md](../../../../docs/03.spec/01.directory-and-naming.md)・[07.scripts.md](../../../../docs/03.spec/07.scripts.md)・[08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md)・`docs/04.user-guide/` 全 5 ファイルおよび同期先 `template/management/01.manual/`・`README.md`・`.gitattributes`・`template/AGENTS.md` を新仕様へ反映済み）。
- **ADR の要否判断**：不要（2026-12-18 人間承認済み：案 E 採用および即時切替の比較・判断経緯は関連議事録 [20261216-225552-discussion-unified-cli-entrypoint.md](../../../02.discussions/20261216-225552-discussion-unified-cli-entrypoint.md) へ記録済みであり、規範仕様はポリシーおよび仕様書 01/07/08 章へ反映済みのため）。
- **関連記録への導線確認**：関連議事録（[20261216-225552-discussion-unified-cli-entrypoint.md](../../../02.discussions/20261216-225552-discussion-unified-cli-entrypoint.md)）との相互参照・相対リンク、関連ポリシー／仕様書リンク、およびレビュー記録（[review/index.md](review/index.md)）のリンク整合を確認済み。

## 親子チケット・関連

- 関連議事録：[20261216-225552-discussion-unified-cli-entrypoint.md](../../../02.discussions/20261216-225552-discussion-unified-cli-entrypoint.md)
- 関連ポリシー：[07.script-policy.md](../../../../docs/02.policy/07.script-policy.md)
- 関連仕様：[07.scripts.md](../../../../docs/03.spec/07.scripts.md)
- 関連仕様：[08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md)
