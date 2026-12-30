---
id: 20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope
title: 独自スキル・他ツール指示ファイル・管理ルート任意領域への干渉を撤去し aico-* 管理範囲へ限定する
status: open
created: 2026-12-30 20:23:52
updated: 2026-12-30 20:23:52
phase: drafting
phase_status: working
branch: feature/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope
parent: null
children: []
discussions: [20261230-181842-discussion-aico-non-interference-boundary-cleanup]
adrs: [20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence]
---

# 独自スキル・他ツール指示ファイル・管理ルート任意領域への干渉を撤去し aico-* 管理範囲へ限定する

## 概要

[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md) にもとづき、AIco 管轄外資材（導入先独自スキル・他ツール既定指示ファイル・管理ルート配下の任意領域）への過剰な同期・削除・診断介入を撤去する。  
スキル同期・削除・検査をすべて `aico-*` 限定へ統一し、`agents/`・`install.py`・`upgrade.py` と一貫した非干渉境界へ戻す。

## AC（受け入れ条件）

- [ ] 1：`sync_agents.py`（`_lib/agents_sync.py`）のスキルミラー同期・孤児削除・空ディレクトリ掃除・ツール無効化時の削除が `aico-*` スキルのみを対象とし、`.agents/skills/`・`.claude/skills/`・`.github/skills/` 配下の非 `aico-*` 独自スキルを書き換えも削除もしないこと。
- [ ] 2：独自スキル読込不可時の退避処理（`plan.unsynced`）および関連する独自スキル同期テストを撤去すること。
- [ ] 3：`doctor.py` によるスキル配下 `scripts/` および禁止拡張子検査（Category 3）、`SKILL.md` 規約・エンコーディング・frontmatter 検査（Category 4）、`AICO:OVERRIDE` マーカー検査（Category 5）が `aico-*` スキルのみを対象とし、非 `aico-*` 独自スキル（画像・Shift_JIS・`scripts/`・複雑な YAML を含む場合）でエラーも警告も出ないこと。
- [ ] 4：既存導入先向け移行対応として、`tools/aico update` 時に `.agents/skills/` と同期先（`.claude/skills/`・`.github/skills/`）の両方に存在する非 `aico-*` スキルを自動削除せず一度だけ検出し、各自管理への移行案内を出力すること（`doctor.py` の常時警告にはしないこと）。
- [ ] 5：`doctor.py` Category 3 で `GEMINI.md`・`.github/copilot-instructions.md` の存在のみを理由とする `WARN` を撤廃すること。
- [ ] 6：チケット配下の `artifacts/` や Runbook 添付物など、導入先へ運用を委ねた管理ルート配下の任意領域にある `.md` ファイルを `doctor.py` Category 6・7 の検査対象外とすること。
- [ ] 7：確定した仕様に合わせてポリシー（`docs/02.policy/06.agent-and-skills.md`・`07.script-policy.md`）、仕様書（`docs/03.spec/01.directory-and-naming.md`・`05.agent-config.md`・`06.skills.md`・`07.scripts.md`・`08.adoption-and-migration.md`）、ユーザーガイド・マニュアル（`docs/04.user-guide/`・`template/management/01.manual/`）を更新すること。
- [ ] 8：自動テストを更新・追加し、Linux および Windows 11（管理者／通常権限）で `python3 -m unittest discover -s tests -v` 全件通過と `tools/aico doctor --strict` 通過を確認すること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー（`installer/`）・ポリシー／仕様書／ガイド（`docs/`）・自動テスト（`tests/`）の調査・設計・実装・検証とする。
- **未決事項**：次の点は `aico-ticket-plan` で確定する。
  - `tools/aico update` 時の既存独自スキルコピー移行案内の実装方式（マイグレーションスクリプト／`upgrade.py` 検出出力）
  - `management/` 配下で `doctor.py` Category 6・7 から除外する任意領域の厳密な対象一覧（チケット `artifacts/`・Runbook 添付物・`management/custom/` 直下等）と、`archive_record.py` のリンク書換時に非 UTF-8 ファイルへ遭遇した場合の扱い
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

- 議事録：[20261230-181842-discussion-aico-non-interference-boundary-cleanup](../../02.discussions/20261230-181842-discussion-aico-non-interference-boundary-cleanup.md)
- 関連 ADR：[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md)
- 対となる後続チケット：[20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence](../20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence/index.md)
- 中止した旧チケット：[20261229-161847-ticket-mirror-all-custom-skill-files](../20261229-161847-ticket-mirror-all-custom-skill-files/index.md) / [20261229-135147-ticket-bundle-yaml-parser-for-skill-check](../20261229-135147-ticket-bundle-yaml-parser-for-skill-check/index.md)
