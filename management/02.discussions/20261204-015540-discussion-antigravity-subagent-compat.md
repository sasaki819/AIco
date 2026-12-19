---
id: 20261204-015540-discussion-antigravity-subagent-compat
title: Antigravity（正規 CLI・ACP ハーネス）におけるサブエージェント互換性と運用方針の整理
status: done
created: 2026-12-04 01:55:40
updated: 2026-12-04 02:01:35
tickets:
  - 20261204-020109-ticket-antigravity-subagent-compat
adrs: []
---

# Antigravity（正規 CLI・ACP ハーネス）におけるサブエージェント互換性と運用方針の整理

## 概要

Antigravity 環境で 3 段階ワーカー（`worker-high`・`worker-middle`・`worker-low`）およびモデルティア指定が機能しなかった事象について原因を切り分け、対応方針を合意した。  
正規 Antigravity 向けフロントマター出力の見直し（`subagent: true`・`mainAgent: false`・`tools`）および外部 ACP / ローカルハーネス環境向けのフォールバック原則・ガイド追記を扱う改修チケット `20261204-020109-ticket-antigravity-subagent-compat` を起票し、本議事録を完了（`done`）とした。

## 背景

チケット `20261203-225030-ticket-compact-agents-md` のレビューおよび再確認工程において、Happier 経由の Antigravity ACP セッション上で以下 3 点の事象が観測された。

* **事象 A**：`.agents/agents/worker-{high,middle,low}.md` が `invoke_subagent` の利用可能サブエージェント一覧に現れず、ビルトインの `research`・`self` のみ利用可能であった。
* **事象 B**：`invoke_subagent` で `flash` / `flash_lite` ティアを指定すると `failed to fetch tiered models for subagent model resolution: PlatformClient is nil` で失敗し、`inherit` のみ動作した。
* **事象 C**：サブエージェント内での `run_command` 実行が `sandbox server: ... connection reset by peer` で失敗した。

## 確認した事実と仮説

* **確認した事実**：
  * 稼働プロセスおよび `~/.happier/tools/agy-acp-server/install-state.json` の実物確認により、当該 ACP セッションは正規の `/home/sasaki/.local/bin/agy`（1.5.20）ではなく、Happier 導入の `agy_acp_server.par`（`installedVersion: "1.3.0"`）および `localharness_external` で動作していた。
  * `agy_acp_server.par`（1.3.0）および `localharness_external` のバイナリ文字列上、`.agents/agents`・`agents/*/agent.md` の探索記述は 0 件であり、`localharness_external` 内に `"PlatformClient is nil"`・`"failed to fetch tiered models for subagent model resolution: %w"`・`"connecting to sandbox server: %w"` が存在した。また `subagent: true` を持つプラグイン側エージェントも当該 ACP セッションの `<subagents>` には渡っていなかった。
  * 正規 `agy`（1.5.20）では、`model` の許容値バリデーションが `'inherit'`, `'flash'`, `'pro'`, `'flash_lite'` の 4 種となっており、[05.agent-config.md](../../docs/03.spec/05.agent-config.md) および [05.worker-models.md](../../docs/04.user-guide/05.worker-models.md) の記述と一致していた。
  * リポジトリ直下で `agy --add-dir <repo> agents` を実行すると `.agents/agents/worker-{high,low,middle}.md` は検出された（`--add-dir` 無しの `agy agents` ではプラグインのみ表示）。
  * 一方、`agy`（1.5.20）内の組み込み Markdown エージェント仕様説明には、`` `subagent: true` and `mainAgent: false`, so it stays a subagent. `` および `` `tools`: always write it, since an omitted `tools` gets only a small read-only default set. `` との記載がある。現行の [agents_sync.py](../../template/management/scripts/_lib/agents_sync.py) が出力する Antigravity 向けファイルは `name`・`description`・`model` のみであり、`subagent`・`mainAgent`・`tools` を出力していない。`/tmp` での実験でもフラグ省略ファイルはメインエージェント一覧（`agy agents`）に表示され、`subagent: true, mainAgent: false` を付与するとメイン一覧から外れた。
* **仮説**：
  * 正規の Antigravity（Desktop アプリおよび `agy` 1.5.20）環境においても、現行の `worker-{high,middle,low}.md`（`subagent`・`tools` 未指定）ではサブエージェント一覧に載らない、または起動時に編集・コマンド権限のない読み取り専用ツールセットに制限される可能性がある。
* **未確認事項**：
  * 正規の Antigravity Desktop または `agy -p` の実会話上で、現行のままおよび `subagent: true` / `mainAgent: false` / `tools` 付与時の `invoke_subagent` 動作比較（外部 API 呼び出しを伴うため未実測）。

## 議論・合意事項と理由

* **論点 1：正規 Antigravity 向けフロントマター仕様（`subagent` / `mainAgent` / `tools`）**
  * Antigravity アダプター固有項目として `subagent: true` と `mainAgent: false` を付与する方向で合意した。理由：3 段階ワーカーは親エージェントから委譲される専用サブエージェントであり、メインエージェント選択欄への混入を防ぎつつサブエージェント対象として認識させる必要があるため。
  * `tools` については、役割単位で一律に編集権限を削るのではなく基本の読取・編集・コマンド実行ツールを許可し、変更可否は親からの 5 項目委譲プロンプトで制御する設計を基本線とする。ただし有効ツール名（`read_file` / `edit_file` / `write_file` 系と `view_file` / `replace_file_content` / `write_to_file` 系の互換性）と省略時挙動は、チケット工程で正規 `agy` 実機による最小検証を行ってから確定する。
* **論点 2：ACP / 外部ハーネス制約とフォールバック原則**
  * [05.agent-config.md](../../docs/03.spec/05.agent-config.md) の委譲規約へフォールバック原則を追加し、[05.worker-models.md](../../docs/04.user-guide/05.worker-models.md)（および配布マニュアル）へ外部 ACP ハーネス制約の補足注記を追記する方向で合意した。
  * 理由：外部ハーネス／ACP ランタイムの制約によりカスタムワーカー未読込やティア解決失敗が発生しても、利用可能な独立サブエージェント（`research`・`self` 等）および `inherit` へ安全にフォールバックし、制約事項を記録へ明記できれば親セッションの自己追認による品質低下を防げるため。

## 未決事項

以下は後続チケット [20261204-020109-ticket-antigravity-subagent-compat](../04.tickets/archived/20261204-020109-ticket-antigravity-subagent-compat/index.md) の計画・調査工程（`aico-ticket-plan`）で詰める。

* 正規 `agy`（1.5.20）実機検証による `subagent: true` / `mainAgent: false` / `tools` 省略時の挙動確認および互換ツール名リストの確定。
* フォールバック規約を仕様書・ガイドに加えて各スキル本文（`aico-review` 等）へどこまで反映するか。

## 関連

* 後続チケット：[20261204-020109-ticket-antigravity-subagent-compat](../04.tickets/archived/20261204-020109-ticket-antigravity-subagent-compat/index.md)
* 対象仕様：[05. エージェント設定・同期・ワーカー仕様](../../docs/03.spec/05.agent-config.md)
* 対象方針：[06. エージェント・スキル方針](../../docs/02.policy/06.agent-and-skills.md)
* 対象ガイド：[05. おすすめ worker_models 設定例](../../docs/04.user-guide/05.worker-models.md)
* 関連実装：[agents_sync.py](../../template/management/scripts/_lib/agents_sync.py)
