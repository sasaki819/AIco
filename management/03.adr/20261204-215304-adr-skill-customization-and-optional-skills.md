---
id: 20261204-215304-adr-skill-customization-and-optional-skills
title: プロジェクト固有優先原則・オプショナルスキル制御およびスキル別オーバーレイ機構の採用
status: accepted
created: 2026-12-04 21:53:04
updated: 2026-12-04 22:00:08
superseded_by: null
discussions:
  - 20261204-124630-discussion-skill-customization-and-write-markdown
tickets:
  - 20261204-220008-ticket-optional-skills-and-write-markdown
  - 20261204-220008-ticket-skill-project-override-overlay
---

# プロジェクト固有優先原則・オプショナルスキル制御およびスキル別オーバーレイ機構の採用

## 概要

導入先プロジェクト独自の規約・スキルと AIco 組み込みスキルの衝突（二重適用）を防ぎつつ、プロジェクト固有の細かいチューニングを安全に適用できるようにする。  
そのために「3 段階の優先順位原則」「`optional_skills` による物理オプトアウトと退避原本」「`aico-write-markdown` への改名・刷新」「`sync_agents` によるスキル別オーバーレイ自動注入」の 4 方針を採用する。

## 背景

導入先プロジェクトで独自導入していた Markdown 記述スキルと AIco 組み込みの `aico-markdown-write` が並存した際、`aico-ticket-plan` が両方のルールへ適合するか検証する計画を出力した。  
原因は、AIco の `AGENTS.md`・スキル本文に「プロジェクト固有規約との重複時はプロジェクト側を優先し二重適用しない」原則が明文化されていないこと、および成果物ルールである `aico-markdown-write` を物理的に無効化する手段がないことにある。

あわせて、今後の導入先運用では Markdown ルール以外にも「レビュー使用モデルの指定」「GitHub Issues 運用の強制」「プロジェクト独自の ADR 記録基準」など、スキル単位の細かいチューニング需要がある。  
AIco 由来領域（`.agents/skills/aico-*`）の直接改造を禁止したまま、アップグレード耐性とコンテキスト効率を両立するカスタマイズ機構が必要となった。

## 決定事項

以下の 4 方針を採用する。

### 1. 規約・スキルの 3 段階優先順位と二重適用禁止

`AGENTS.md` および各 `aico-*` スキルに以下の優先順位を明文化し、同一対象でルールが重複する場合は最上位のみを適用して二重適用しないこととする。

1. **プロジェクト固有（最優先）**：`AGENTS.md` マーカー外・プロジェクト独自スキル・スキル別オーバーレイ
2. **AIco 組み込み規約・スキル（既定）**：`optional_skills` で有効な標準スキル
3. **個人（ユーザーレベル）設定・スキル（補完）**：プロジェクト・AIco 側で定めがない範囲に適用

### 2. `optional_skills` による物理オプトアウトと退避原本（経路 Y）

`aico-manifest.json` に `optional_skills` オブジェクト（スキル名と 1 対 1 の `true` / `false`、既定はすべて `true`）を導入する。

| 対象スキル | 種別・位置づけ |
| :--- | :--- |
| `aico-write-markdown` | 成果物ルール（プロジェクト独自 Markdown 規約と衝突しやすい） |
| `aico-ticket-pr` | PR/MR 文面生成（複数テンプレート運用等で不要になる任意機能） |
| `aico-create-runbook` | Runbook 作成（定常運用を使わないプロジェクトで除外可能） |
| `aico-runbook-run` | Runbook 実施（定常運用を使わないプロジェクトで除外可能） |
| `aico-archive` | 記録アーカイブ（小規模・短期案件で除外可能） |
| `aico-feedback` | AIco 本体向けフィードバック（クローズド運用で除外可能） |

* **配置制御**：`false` のスキルは `.agents/skills/<skill-name>/` および各ツール同期先から除外・削除し、AI が参照しない状態にする。
* **退避原本の保持**：上記 6 スキルの原本は AIco 由来領域内の `<management_root>/templates/optional-skills/<skill-name>.md`（`SKILL.md` 以外のファイル名）として保持し、`tools/aico.sh init` / `sync_agents` だけでオフラインかつ現行バージョンのまま有効・無効を往復可能にする。

### 3. `aico-write-markdown` への改名と Vault 最新版反映

* スキル名を `aico-markdown-write` から `aico-write-markdown` へ変更する。
* ルールの縮小は行わず、Vault の最新 `public/it/ai/policy/AI向けMarkdown文書作成ルール.md`（`docs/01.tips/write-markdown.md` と同内容）をベースに、AIco 固有の技術要件（UTF-8/LF・H1 単一・コードブロック言語識別子・Mermaid 二重引用符・管理記録間の相対リンクと frontmatter 不変 ID）を統合して刷新する。

### 4. スキル別オーバーレイ自動注入機構とモデル指定の扱い

* **オーバーレイ配置先**：導入先はプロジェクト固有領域 `<management_root>/custom/skills/<skill-name>.md` へ、対象スキルに対する追記・上書きルールを配置する。
* **`sync_agents` によるマーカー自動注入**：`sync_agents`（および `upgrade`）実行時に、オーバーレイが存在するスキルのみ `.agents/skills/<skill-name>/SKILL.md` の専用マーカー領域（`<!-- AICO:OVERRIDE:BEGIN -->` 〜 `<!-- AICO:OVERRIDE:END -->`）へ内容を自動注入して各ツールへ同期する。
* **モデル指定の扱い**：レビュー等のワーカー段階変更（例：常に `worker-high` を使う）はオーバーレイで指定する。3 段階外の特定モデルが必要な場合は、既存の保護領域である導入先独自サブエージェント定義（`worker-*` 以外）を配置し、オーバーレイから委譲先として指定する。

## 採用理由

* **二重適用の確実な防止**：規約文言（優先順位）だけでは AI の解釈揺れが残るため、成果物ルールや任意スキルを物理的に除外できる `optional_skills` を併用することで確実性を高める。
* **導入価値の維持**：Markdown ルール未整備のプロジェクトでは、AIco を導入するだけで出力品質が向上するメリットが大きいため、ルール縮小は行わず最新ルールへ刷新する。
* **オフライン往復と版固定の保証**：再有効化を `tools/aico.sh update` 依存にすると意図しないバージョン追従を強制してしまうため、退避原本（`optional-skills/`）を保持する。
* **コンテキスト効率と読み忘れ防止の両立**：`sync_agents` によるマーカー自動注入であれば、未設定スキルは 1 行も増えずコンテキストを圧迫しない一方、設定したスキルは起動時に確実に AI のコンテキストへ載る。
* **既存アーキテクチャとの整合**：マニフェストは配置制御（`true` / `false`）に責務を絞り、モデル指定も既存の 3 段階ワーカー方針（`docs/02.policy/06.agent-and-skills.md`）と独自サブエージェント保護仕様を壊さず実現できる。

## 採用しなかった案

* **`aico-write-markdown` のルール縮小（構造要件のみ残す案）**：ルール未整備プロジェクトにおける品質向上メリットを損なうため却下した。
* **マニフェストへの代替スキル名指定（`write_markdown_skill` 等）**：セットアップの機械処理では on/off しか使わず、`AGENTS.md` マーカー外との二重管理を招きやすいため却下した。
* **再有効化を `tools/aico.sh update` に委ねる方式（経路 X）**：再有効化時に意図しない本体バージョン追従やオンライン参照を強いるため却下した。
* **スキル別オーバーレイの実行時参照方式**：AI がファイル存在確認を忘れるリスクと、未設定スキルでも毎回探索するオーバーヘッドがあるため却下した。
* **`AGENTS.md` マーカー外のみでの運用強化**：スキル別の細かいチューニングが増えるほど全セッションの常時コンテキストが肥大化するため却下した。
* **マニフェストへのスキル別モデル定義追加**：ツール別アダプタと 3 段階ワーカー方針が複雑化するため却下した。

## 影響と見直し条件

### 影響

* **変更対象**：`template/AGENTS.md`・`template/.agents/skills/`・`template/management/aico-manifest.json`・`template/management/templates/optional-skills/`・`template/management/scripts/`（`init.py` / `sync_agents.py` / `doctor.py` / `_lib/`）・`installer/`（`install.py` / `upgrade.py` / `migrations/`）・`docs/`・`tests/`。
* **マイグレーション**：既存導入先の `aico-manifest.json` へ `optional_skills` の既定値（すべて `true`）を補完する後方互換マイグレーションが必要となる（`aico-markdown-write` から `aico-write-markdown` への差し替えは既存ミラー機構＋マイグレーションで対応する）。
* **実装計画**：以下の 2 チケットへ分割して段階的に実装する。
  1. `aico-write-markdown` 改名・Vault 最新版反映・優先順位明文化・`optional_skills`（6 スキル・経路 Y）導入
  2. スキル別オーバーレイ自動注入機構（`management/custom/skills/` からのマーカー注入・`upgrade` / `doctor` 対応）

### 見直し条件

* オーバーレイ機構の導入後、本体スキル改訂との意味的競合が頻発して導入先の保守負荷が高くなった場合は、オーバーレイの構造化（前処理／後処理フック分離等）を再検討する。
* 導入先から 3 段階ワーカー（`high` / `middle` / `low`）では表現しづらい用途別モデル管理の要望が継続的に増えた場合は、`worker_models` の拡張を再検討する。

## 関連

* 議事録：[20261204-124630-discussion-skill-customization-and-write-markdown.md](../02.discussions/20261204-124630-discussion-skill-customization-and-write-markdown.md)
* 関連ポリシー：[06. エージェント・スキル方針](../../docs/02.policy/06.agent-and-skills.md) / [08. 導入・カスタマイズ・更新方針](../../docs/02.policy/08.adoption-and-updates.md)
* チケット 1：[20261204-220008-ticket-optional-skills-and-write-markdown](../04.tickets/archived/20261204-220008-ticket-optional-skills-and-write-markdown/index.md)
* チケット 2：[20261204-220008-ticket-skill-project-override-overlay](../04.tickets/archived/20261204-220008-ticket-skill-project-override-overlay/index.md)
