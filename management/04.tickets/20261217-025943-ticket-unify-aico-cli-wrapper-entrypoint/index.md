---
id: 20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint
title: 人用ラッパーを tools/aico と tools/aico.bat へ統一し既存 aico.sh から移行する
status: open
created: 2026-12-17 02:59:43
updated: 2026-12-17 02:59:43
phase: drafting
phase_status: working
branch: feature/20261217-025943-ticket-unify-aico-cli-wrapper-entrypoint
parent: null
children: []
discussions: [20261216-225552-discussion-unified-cli-entrypoint]
adrs: []
---

# 人用ラッパーを tools/aico と tools/aico.bat へ統一し既存 aico.sh から移行する

## 概要

[OS共通の単一エントリポイント化と既存ラッパー移行方針の検討](../../02.discussions/20261216-225552-discussion-unified-cli-entrypoint.md) の結論に基づき、人用コマンド入口を **案 E（`tools/aico` + `tools/aico.bat` の gradlew / mvnw 方式）** へ統一し、OS 共通のコマンド表記（`tools/aico <機能名>`）と既存 `tools/aico.sh` からの即時切替移行を実装する。  
あわせて Windows 11 実機検証で判明した Git Bash 非 `uv` 環境の WindowsApps `python3.exe` スタブ問題（`RC=49`）を `template/tools/aico` の実行可能確認＋`py -3` フォールバックで解消する。  
なお、AIco 本体ルート直下の運営領域（`tools/aico`・`management/01.manual/`・`management/scripts/` 等）は配布原本分離規約に従い手作業で改造せずリリース前自己適用（`update --source .`）へ委ねる。

## AC（受け入れ条件）

- [ ] 配布原本 `template/tools/aico`（旧 `template/tools/aico.sh` から改名・LF・実行権限付与）および `template/tools/aico.bat`（CRLF 維持）が整備され、`template/tools/aico` は `uv` 不在時に実行可能確認を行って WindowsApps の `python3.exe` スタブを回避し `py -3` / `python` へフォールバックできること
- [ ] `installer/install.py` が新規導入時に `tools/aico`・`tools/aico.bat` を配置（カスタム `--management-root` 反映・事前衝突検査含む）し、`installer/upgrade.py` が既存導入先へ `tools/aico` を配置しつつ既知の旧 AIco 管理ファイル `tools/aico.sh` のみを自動削除すること（`tools/` 配下の導入先独自ファイルは保護し、`--dry-run` 時は作成・削除予定を明示して実ファイルを変更しないこと）
- [ ] 配布スクリプトの案内・修復メッセージ（`template/management/scripts/{_launcher,doctor,update}.py`・`installer/install.py`）およびドキュメント（`README.md`・`docs/02.policy/07.script-policy.md`・`docs/03.spec/{01,07,08}`・`docs/04.user-guide/` および同期先 `template/management/01.manual/`・`template/AGENTS.md`）が `tools/aico <機能名>` 表記へ統一され、`cmd.exe` の `\` 読み替え注記がガイドへ集約され、`template/AGENTS.md` 等の保護対象表記に拡張子なし `tools/aico` が明記されていること
- [ ] リポジトリルートの `.gitattributes` および `docs/04.user-guide/01.getting-started.md`（同期先 `template/management/01.manual/01.getting-started.md`）の推奨設定例へ `tools/aico text eol=lf` が追加されていること
- [ ] `docs/04.user-guide/` と `template/management/01.manual/` の完全一致が維持され、`tools/aico` 実行・カスタム管理ルート・`aico.sh` → `aico` アップグレード削除・独自ファイル保護・`--dry-run` 非変更を含む自動テスト（`tests/`）が整備されたうえで、Linux および Windows 11 検証環境（管理者・通常ユーザー権限）の自動テスト全件および `doctor.py --strict` が通過すること

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー／アップグレード（`installer/`）・ポリシー／仕様書／ユーザーガイド（`docs/`・`README.md`・`.gitattributes`）・自動テスト（`tests/`）の改修および Linux／Windows 11 検証環境でのテスト検証（ルート直下の AIco 運営領域は手作業改造しない）
- **未決事項**：AIco 本体の `AGENTS.md`（マーカー外）および `management/05.runbooks/`（`release-version`・`review-worker-models`）の `tools/aico.sh` 表記を本チケット内で更新するか、リリース自己適用後に更新するかの切り分け（`aico-ticket-plan` にて確認・合意する）
- **着手合意**：未合意

## 現在地

- **状況**：起票完了
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：DoR を確認し `aico-ticket-start` で作業ブランチを作成する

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

- 関連議事録：[20261216-225552-discussion-unified-cli-entrypoint.md](../../02.discussions/20261216-225552-discussion-unified-cli-entrypoint.md)
- 関連ポリシー：[07.script-policy.md](../../../docs/02.policy/07.script-policy.md)
- 関連仕様：[07.scripts.md](../../../docs/03.spec/07.scripts.md)
- 関連仕様：[08.adoption-and-migration.md](../../../docs/03.spec/08.adoption-and-migration.md)
