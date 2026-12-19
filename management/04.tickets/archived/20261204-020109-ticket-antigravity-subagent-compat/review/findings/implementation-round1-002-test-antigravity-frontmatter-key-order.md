---
id: implementation-round1-002-test-antigravity-frontmatter-key-order
title: tests/ における Antigravity frontmatter キー順および plan_sync 直接検証の追加
status: done
created: 2026-12-04 09:11:32
updated: 2026-12-04 10:25:42
severity: minor
reviewer: research (inherit fallback)
---

# tests/ における Antigravity frontmatter キー順および plan_sync 直接検証の追加

## 対象

* **対象ファイル**: [test_lib.py](../../../../../../tests/test_lib.py) L309-366（関連: [plan.md](../../plan.md)、[agents_sync.py](../../../../../../template/management/scripts/_lib/agents_sync.py)）
* **比較基点**: `b21d8b4`（`main` ブランチ）

## 指摘内容と根拠

[plan.md](../../plan.md) の合意仕様「1. Antigravity ワーカー定義の出力仕様」では、出力キー順を **`name` → `description` → `model`（非空時のみ） → `subagent` → `mainAgent` → `tools`** と定めている。

[agents_sync.py](../../../../../../template/management/scripts/_lib/agents_sync.py) 実装はこの順序で出力しているが、[`test_worker_adapters_antigravity_and_copilot_spec`](../../../../../../tests/test_lib.py#L309-L366) では `assertIn` および `parse_frontmatter` の辞書値比較のみを行っており、frontmatter のキー出力順を検証していない。また、同単体テストでは `_render_markdown_worker` にテスト側から `extra_fields` を直接渡しており、`plan_sync` 経路での Antigravity 出力構築の単体テストが不足している。

* **修正案**: [`test_worker_adapters_antigravity_and_copilot_spec`](../../../../../../tests/test_lib.py#L309-L366) にて `list(ag_fm.keys()) == ["name", "description", "model", "subagent", "mainAgent", "tools"]` と `list(ag_empty_fm.keys()) == ["name", "description", "subagent", "mainAgent", "tools"]`、および `plan_sync` 経由のキー順・フィールド検証を追加する。

## 採否判断（人間選別）

採用（`in-progress`）：人間の明示指示（「どちらも対応して下さい」）に基づき、キー順および `plan_sync` 経路の単体検証を追加する。

## 修正内容

* **修正概要**: [`test_worker_adapters_antigravity_and_copilot_spec`](../../../../../../tests/test_lib.py#L309-L412) に以下を追加した。
  * `_render_markdown_worker` の出力（`model` 非空時・空時）に対する `list(fm.keys())` 順序検証（`["name", "description", "model", "subagent", "mainAgent", "tools"]` および `["name", "description", "subagent", "mainAgent", "tools"]`）。
  * 一時ディレクトリおよび [`AicoContext`](../../../../../../template/management/scripts/_lib/manifest.py#L28-L32) を用いた [`plan_sync`](../../../../../../template/management/scripts/_lib/agents_sync.py#L139-L212) の直接呼び出し検証（`.agents/agents/worker-high.md` および `.agents/agents/worker-low.md` のキー順・ブール値テキスト出力・`tools` リスト・`model`/`effort` 省略）。
* **関連コミット・検証**: 作業ブランチ `feature/20261204-020109-ticket-antigravity-subagent-compat` 上の未コミット差分として反映。`python3 -m unittest discover -s tests -v`（40/40 OK）および `tools/aico.sh doctor --strict --json`（`OK=9, WARN=0, ERROR=0`）を通過確認済み。

## 独立再確認結果

* **判定**: 解消（`done`）
* **確認内容**: [`test_worker_adapters_antigravity_and_copilot_spec`](../../../../../../tests/test_lib.py#L309-L412) にて `_render_markdown_worker`（`model` 非空・空）および `plan_sync` 直接実行（`worker-high.md`・`worker-low.md`）の両経路でキー順（`name -> description -> model -> subagent -> mainAgent -> tools`、空時は `model` 省略）、`subagent: true` / `mainAgent: false`（`parse_frontmatter` 文字列値含む）、`tools` 6種、`effort` 非出力を検証していることを実物照合した。
* **実行環境・未確認事項**: 独立コンテキスト（`research` + `inherit` フォールバック・読み取り専用）で実物照合。親セッション側で `python3 -m unittest discover -s tests -v`（40/40 OK）および `tools/aico.sh doctor --strict --json`（`OK=9`）を通過済み（サブエージェント単体でのコマンド実行・Desktop GUI は未確認）。
