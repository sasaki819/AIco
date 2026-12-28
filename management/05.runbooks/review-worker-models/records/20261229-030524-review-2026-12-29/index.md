---
id: 20261229-030524-review-2026-12-29
title: 2026-12-29 worker_models おすすめ設定見直し
status: done
created: 2026-12-29 03:05:24
updated: 2026-12-29 03:38:43
runbook: review-worker-models
followups: []
---

# 2026-12-29 worker_models おすすめ設定見直し

## 概要

[review-worker-models Runbook](../../runbook.md) に従い、2026-12-29 時点における対象 4 ツール（Claude Code・Codex・Antigravity・GitHub Copilot）の最新モデル・`effort`・サブエージェント仕様を確認し、[docs/04.user-guide/05.worker-models.md](../../../../../docs/04.user-guide/05.worker-models.md)・[template/management/01.manual/05.worker-models.md](../../../../../template/management/01.manual/05.worker-models.md) の推奨設定更新および AIco 本体 [management/aico-manifest.json](../../../../aico-manifest.json) への反映を実施した。

## ステップ実施状況

- **完了済み**：手順 1（実施記録作成・現行仕様確認）、手順 2（対象 4 ツール仕様確認）、手順 3（推奨更新案の策定と人間承認）、手順 4（ガイド 2 ファイルの更新とバイト単位完全一致同期）、手順 5（自動テスト 213 件全通過・`doctor` 検証）、手順 6（`management/aico-manifest.json` 更新・`sync_agents`・`doctor` 検証）、手順 7（公開境界チェック・人間承認・`status: done` 確定・`rebuild_indexes.py`・`doctor --strict` 最終検証）
- **未完了**：なし
- **次に行うこと**：なし（本定期見直しは完了）
- **判断理由**：Claude 5.6 世代（Opus 5.6 / Sonnet 5.6）、GPT-6.3 Astra、Gemini Helium 等の新世代モデル公開および各ツールのコスト・推論特性の変化を踏まえ、役割別の精度と速度・コスト効率を両立する構成へ見直した。あわせて AIco 本体 `management/aico-manifest.json` へ最新おすすめ設定を反映し、`sync_agents` で 6 件のワーカー定義を同期した。

## 実行結果と添付

### 対象 4 ツールの仕様確認結果（2026-12-29 時点）

| ツール | 確認手法・実行環境 | 確認結果（モデル・`effort` 仕様） | 判断・反映内容 |
| :--- | :--- | :--- | :--- |
| **Claude Code** | ローカル CLI バージョン確認（`2.1.358`）＋公式ドキュメント照合（セッション内 `/model` は未実施） | 公式エイリアス `opus`（Opus 5.6）・`sonnet`（Sonnet 5.6）・`haiku`（Haiku 5.5）有効。`effort`（`low`〜`max`）対応、出力キー（`model` / `effort`）変更なし | `opus/high`・`opus/low`・`sonnet/low` へ見直し（`middle` は Opus の推論力を保ちつつ `low` で速度とコストを抑え、`low` は Sonnet を `low` で精度と効率を両立）。ガイド固定 ID 例も `claude-opus-5-6` へ更新し本体へ反映 |
| **Codex** | ローカル実機 `codex-cli 0.180.0` で `codex debug models` 実行確認 | `vis=list` の最優先世代に `gpt-6.3-astra`（`low`〜`persistent` 対応）を追加確認。`gpt-6.2-sol`・`gpt-6.1-terra` も提供継続（`gpt-5.6-sol` は廃止済み）。出力キー（`model` / `model_reasoning_effort`）変更なし | `gpt-6.3-astra/high`・`gpt-6.2-sol/high`・`gpt-6.2-sol/low` へ更新（高難度推論を最新世代 Astra へ上げ、`middle` は Sol の `high` で精度を底上げ）し本体へ反映 |
| **Antigravity** | ローカル実機 `agy 1.6.4`（`agy models`・内蔵仕様確認）＋公式 `models.md`・`subagents.md` 照合 | 新モデル Gemini Helium が提供開始された一方、カスタムサブエージェント定義は抽象ティア（`pro`・`flash`・`flash_lite`・`inherit`）のみ受理・`effort` 未使用の仕様に変更なし | 現行維持（`pro/""`・`flash/""`・`flash_lite/""`）。ティア側で最新モデルへ自動追従するため変更不要 |
| **GitHub Copilot（VS Code）** | ローカル VS Code バージョン確認（`1.151.1`）＋公式ドキュメント照合（VS Code 上の `Ctrl+Space` 補完は未実施） | `claude-opus-5.6`・`gpt-6.3-astra`・`gpt-6.2-sol`・`gemini-4-neon`・`gemini-helium` 等が GA 提供中。VS Code `.agent.md` の出力キー（`model` / `reasoning-effort`）に変更なし | `claude-opus-5.6/high`・`gpt-6.2-sol/high`・`gpt-6.2-sol/low` へ更新（高難度推論の精度と効率を改善し、組織ポリシー等で Opus 5.6 を利用できない環境向けの高度な推論代替として `gemini-4-neon/high` を補足）し本体へ反映 |

### 変更・検証結果（実行環境：Linux / Python 3.13.18 / `uv` / `main` ブランチ別 worktree）

- **ガイド更新（バイト単位完全一致）**：[docs/04.user-guide/05.worker-models.md](../../../../../docs/04.user-guide/05.worker-models.md) および [template/management/01.manual/05.worker-models.md](../../../../../template/management/01.manual/05.worker-models.md) の `最終確認日`・見出し日付（`2026-12-29`）・おすすめ設定表・JSON 記入例・補足を同期更新（`cmp -s` でバイト一致確認済み、ルート `management/01.manual/05.worker-models.md` は未編集）。
- **AIco 本体同期**：[management/aico-manifest.json](../../../../aico-manifest.json) を更新し `tools/aico sync_agents` を実行 → 作成／更新 6 件（`.claude/agents/worker-{middle,low}.md`・`.codex/agents/worker-{high,middle}.toml`・`.github/agents/worker-{high,middle}.agent.md`）、削除 0 件。
- **自動テスト**：`uv run -m unittest discover -s tests -v`（最新 `main` コミット `4d7a84b` 上）→ **213/213 OK**（`tests/test_user_guide.py` を含む全件通過）。
- **公開境界チェック**：`git diff` および本実施記録ファイルを目視確認し、非公開リポジトリ URL および再配布不可のベンチマーク生数値が含まれていないことを確認済み。
- **一覧再生成・最終診断**：`uv run management/scripts/rebuild_indexes.py --json`（[management/05.runbooks/index.md](../../../index.md) 更新）→ `tools/aico doctor --strict` で `WARN=0 / ERROR=0` を最終確認。

### 未確認事項

- Claude Code セッション内 `/model` による対話確認（ローカル CLI `2.1.358` の確認および公式ドキュメント照合のみ実施）。
- GitHub Copilot（VS Code）での `.github/agents/worker-high.agent.md` `model:` 行 `Ctrl+Space` 補完による実機確認（ローカル VS Code `1.151.1` の確認および公式ドキュメント照合のみ実施）。

## 異常と引き継ぎ先

- アダプタコード（`template/management/scripts/_lib/agents_sync.py`・`manifest.py`）の改修を要するツール仕様変更は検知されなかったため、引き継ぎチケット起票は不要。
