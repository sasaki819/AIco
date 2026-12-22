---
id: 20261205-204527-discussion-git-rebase-and-index-conflict-handling
title: Git リベース・マージ時の AIco 管理一覧競合解消と運用方針の検討
status: done
created: 2026-12-05 20:45:27
updated: 2026-12-23 05:04:09
tickets:
  - 20261223-050409-ticket-docs-rebase-index-conflict-guide
adrs: []
---

# Git リベース・マージ時の AIco 管理一覧競合解消と運用方針の検討

## 概要

並列開発や複数ワークツリー運用で `origin/main` と分岐した際に発生する Git リベース／マージ作業について、AIco としてスキルや補助機能を用意すべきか、どこまでをプロジェクト固有方針へ委ねるかを検討する。  
現時点では「独立した `aico-rebase` スキルは設けない方向」を暫定仮説とし、具体策の検討は [20261223-034408-discussion-protected-branch-and-team-workflow](20261223-034408-discussion-protected-branch-and-team-workflow.md) へ移管し、本議事録は完了とした。

## 背景

チケット `20261204-220008-ticket-optional-skills-and-write-markdown` の完了・`main` マージ後に `origin/main` へ push しようとした際、別作業で先に push されていた `20261204-225256-ticket-progress-choice-presentation` と分岐が発生した。  
`git rebase --rebase-merges origin/main` で取り込んだ際に AIco 自動生成一覧ファイルの競合が繰り返し発生したことから、リベース対応を AIco のスキルや運用手順として持つべきかという論点が生じた。

## 確認した事実と仮説

* **確認した事実**：
  * 個別管理記録（議事録・ADR・チケット本文・レビュー指摘）はタイムスタンプ ID による 1 件 1 ファイル設計のため、別チケット同士の並列作業ではほぼ競合しない。
  * 一方で、自動生成一覧ファイル（`management/index.md`・`management/02.discussions/index.md`・`management/04.tickets/index.md`）は複数のコミットで高頻度に競合する（今回の `--rebase-merges` では 3 コミット連続で同一系統の一覧競合が発生した）。
  * リベース実行中は detached HEAD 状態になるため、一覧再生成に `uv run management/scripts/rebuild_indexes.py --allow-non-integration` の指定が必要となる。
  * 既存の設計方針（`docs/03.spec/05.agent-config.md`）では、ブランチ命名規約・worktree 方針などの Git 運用方針は導入先プロジェクト固有領域（`AGENTS.md` マーカー外）へ委ねている。
* **仮説**：
  * Git の統合方針（merge / rebase / squash / `--rebase-merges` / PR 必須等）はプロジェクトごとに大きく異なるため、AIco 標準の汎用 `aico-rebase` スキルとして固定手順を持つと導入先方針と衝突しやすい。
  * 一方で、AIco 管理一覧の競合解消自体は AIco 固有の定型作業であり、ガイドへのノウハウ追記または自動再生成の仕組み化による改善余地がある。

## 議論・合意事項と理由

* **暫定整理（2026-12-05）**：
  * **案 A（軽量・最有力候補）**：新規スキルは増やさず、ユーザーガイド（トラブルシューティング等）および既存スキル説明に「rebase / merge 時の `management/**/index.md` 競合は `rebuild_indexes.py --allow-non-integration` で再生成する」手順を明記する。プロジェクト固有の Git 統合方針（例：`git rebase --rebase-merges origin/main`）は各プロジェクトの `AGENTS.md` マーカー外へ記載する。
  * **案 B（技術的自動化）**：並列作業・複数 worktree 運用での手間を減らすため、一覧競合を自動再生成する補助スクリプトやカスタム Git マージドライバの導入を検討する。
  * **案 C（オプショナルスキル化）**：プロジェクト方針を前提としたブランチ同期支援スキルを検討する（ただしコード競合解消はプロジェクト文脈依存であり責務境界に注意が必要）。
* **合意事項**：本日は結論を急がず、実体験した事実と論点を議事録（`in-progress`）として残し、後日改めて議論を再開する。
* **移管と結論（2026-12-23）**：残る論点を後継の議事録へ移管し、次のとおり合意した。
  * Git の統合方針は、導入先プロジェクトに任せる。
  * 直接コミット型での一覧競合は案 A（ガイドへの手順追記）で対応し、マージドライバは用意しない。保護ブランチ環境には「PR 型」運用モードで対応する。
  * AIco リポジトリ自身の `AGENTS.md` マーカー外に、`--rebase-merges` を使う方針を記載する。

## 未決事項

なし（後継の議事録へ移管済み）。

## 関連

* 後継の議事録：[20261223-034408-discussion-protected-branch-and-team-workflow](20261223-034408-discussion-protected-branch-and-team-workflow.md)
* 実装チケット：[20261223-050409-ticket-docs-rebase-index-conflict-guide](../04.tickets/20261223-050409-ticket-docs-rebase-index-conflict-guide/index.md)
* 契機となった先行チケット：[20261204-220008-ticket-optional-skills-and-write-markdown](../04.tickets/archived/20261204-220008-ticket-optional-skills-and-write-markdown/index.md)
* 並列作業で分岐したチケット：[20261204-225256-ticket-progress-choice-presentation](../04.tickets/archived/20261204-225256-ticket-progress-choice-presentation/index.md)
