---
id: implementation-round1-002-script-manual-bypass-prohibition
title: template/AGENTS.md で共有スクリプトの手作業バイパス禁止表現が弱まっている
status: done
created: 2026-12-03 23:45:06
updated: 2026-12-03 23:56:53
severity: minor
reviewer: research-subagent
---

# template/AGENTS.md で共有スクリプトの手作業バイパス禁止表現が弱まっている

## 対象

* 対象ファイル：`template/AGENTS.md`（L10）
* 比較基点：`5f2c66c`（`main`）

## 指摘内容と根拠

変更前は「機械処理は、手作業で行わず `management/scripts/` 配下の共有スクリプトを使用する」と手作業によるバイパスを明示的に禁止していたが、変更後は「機械処理は `<管理ルート>/scripts/` を使う」のみとなり、`docs/02.policy/07.script-policy.md` の手作業代行禁止ガードレールとしての強制力が弱まっている。

* **修正提案**：`機械処理は手作業で行わず management/scripts/ を使う。` のように「手作業で行わず」を補う。

## 採否判断（人間選別）

* **採否**：採用（`in-progress`、2026-12-03 人間承認）
* **理由**：共有スクリプトの手作業バイパス禁止を 6 文字補うだけでガードレール強度を維持できるため。

## 修正内容

* **修正概要**：`template/AGENTS.md` の「スキルとスクリプトの優先」を「機械処理は手作業で行わず `management/scripts/` を使う」へ改め、手作業バイパス禁止の表現を復元した。
* **関連コミット**：未コミット（作業ブランチ `feature/20261203-225030-ticket-compact-agents-md` の作業ツリーに反映済み）

## 独立再確認結果

* **判定**：解消（`done`、独立再確認 Round 1）
* **確認根拠**：`template/AGENTS.md` L11 に「手作業で行わず `management/scripts/` を使う」が復元され、`docs/02.policy/07.script-policy.md` と整合していることを実物照合で確認。
* **実行環境・未確認事項**：Linux 独立読み取り専用ワーカー（コマンド実行は親セッションで代替確認済み）。
