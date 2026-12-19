---
id: implementation-round1-001-spec-tool-specific-key-wording
title: 05.agent-config.md 4.3 節のツール固有キー表現の正確化
status: done
created: 2026-12-04 09:11:32
updated: 2026-12-04 10:25:42
severity: minor
reviewer: research (inherit fallback)
---

# 05.agent-config.md 4.3 節のツール固有キー表現の正確化

## 対象

* **対象ファイル**: [05.agent-config.md](../../../../../../docs/03.spec/05.agent-config.md) L131
* **比較基点**: `b21d8b4`（`main` ブランチ）

## 指摘内容と根拠

`4.3. ツール別ワーカー定義の出力仕様` の「ツール固有キーの吸収」において、現行記述は次の通りとなっている。

```text
ツールごとに `effort` に相当する設定キー名が異なる場合（例：Codex の `model_reasoning_effort`）や、ツール側が未対応の属性・制御項目（例：Antigravity の `subagent`・`mainAgent`・`tools`）は、同期スクリプトのツール別アダプター内で吸収し、マニフェスト側のスキーマ（`model` / `effort`）を均一に保つ。
```

`subagent`・`mainAgent`・`tools` は Antigravity 側が未対応なのではなく、逆に Antigravity 側が要求・対応するツール固有の必須属性・制御項目である（Antigravity 側が未対応なのは共通スキーマ側の `effort`）。文意が「ツール側が未対応の属性＝`subagent`・`mainAgent`・`tools`」と逆転して読める状態になっているため、以下のように修正することを推奨する。

* **修正案**: 「ツール固有の必須属性・制御項目（例：Antigravity の `subagent`・`mainAgent`・`tools`）および特定ツールが未対応の項目（例：Antigravity の `effort`）」のように表現を分離して正確化する。

## 採否判断（人間選別）

採用（`in-progress`）：人間の明示指示（「どちらも対応して下さい」）に基づき、ツール固有の必須属性と未対応項目の表現を分離して正確化する。

## 修正内容

* **修正概要**: [05.agent-config.md](../../../../../../docs/03.spec/05.agent-config.md#L131) の「ツール固有キーの吸収」項目を改訂し、「ツール固有の必須属性・制御項目がある場合（例：Antigravity の `subagent`・`mainAgent`・`tools`）」と「特定ツールが未対応の項目がある場合（例：Antigravity における `effort` の非出力）」へ表現を分離した。
* **関連コミット・検証**: 作業ブランチ `feature/20261204-020109-ticket-antigravity-subagent-compat` 上の未コミット差分として反映。`tools/aico.sh doctor --strict --json`（`OK=9, WARN=0, ERROR=0`）および `python3 -m unittest discover -s tests -v`（40/40 OK）を通過確認済み。

## 独立再確認結果

* **判定**: 解消（`done`）
* **確認内容**: [05.agent-config.md](../../../../../../docs/03.spec/05.agent-config.md#L131) において「ツール固有の必須属性・制御項目（`subagent`・`mainAgent`・`tools`）」と「特定ツールが未対応の項目（Antigravity の `effort` 非出力）」が明確に分離され、4.2 節・4.3 節表および `aico-markdown-write` 規約と整合していることを実物照合した。
* **実行環境・未確認事項**: 独立コンテキスト（`research` + `inherit` フォールバック・読み取り専用）で実物照合。親セッション側で `tools/aico.sh doctor --strict --json`（`OK=9`）および `python3 -m unittest discover -s tests -v`（40/40 OK）を通過済み（サブエージェント単体でのコマンド実行・Desktop GUI は未確認）。
