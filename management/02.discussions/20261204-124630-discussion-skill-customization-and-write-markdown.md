---
id: 20261204-124630-discussion-skill-customization-and-write-markdown
title: aico-write-markdown 刷新・衝突対策およびスキル別プロジェクト固有チューニングの検討
status: done
created: 2026-12-04 12:46:30
updated: 2026-12-04 22:00:08
tickets:
  - 20261204-220008-ticket-optional-skills-and-write-markdown
  - 20261204-220008-ticket-skill-project-override-overlay
adrs:
  - 20261204-215304-adr-skill-customization-and-optional-skills
---

# aico-write-markdown 刷新・衝突対策およびスキル別プロジェクト固有チューニングの検討

## 概要

適用先プロジェクト独自の Markdown 記述スキルと AIco 組み込みの `aico-markdown-write` が衝突（二重適用）した事象を受け、対策方針と関連改善を合意した。  
プロジェクト固有優先原則の明文化、`optional_skills` による物理オプトアウト、スキル名変更（`aico-write-markdown`）および Vault 最新版反映、さらに他スキル全般のプロジェクト固有チューニング機構（オーバーレイ自動注入）を採用する。

## 背景

適用先プロジェクトで `aico-ticket-plan` を実行した際、AI が検証方針として「`aico-markdown-write` とプロジェクト独自スキルの両方に適合するかチェックする」という計画を出力した。  
今回は人間が即座に気付いてプロジェクト側のみ使うよう指示したため実害は出なかったが、AIco を提供されたフレームワークとして使う一般利用者では気付けず二重適用や矛盾が起きる恐れがある。

また、Markdown ルール以外にも「レビューで使うモデル指定」「GitHub Issues 運用の強制」「プロジェクト独自の ADR 記録基準」など、他スキルに対する細かいプロジェクト固有チューニングのニーズがある。

## 確認した事実と仮説

### 確認した事実

* **`aico-markdown-write` の必須指定と直接参照**：`template/.agents/skills/aico-markdown-write/SKILL.md` は管理記録への適用を必須と定義しており、`aico-ticket-plan`・`aico-discuss` など計 10 スキルが本文中で `aico-markdown-write` を直接名指しして従うよう指示している。
* **優先順位の未定義**：`template/AGENTS.md` には「上書き方針はマーカー外へ記載する」とあるが、プロジェクト固有の規約・スキルと AIco 組み込み規約が重複した際に「プロジェクト側を優先し二重適用しない」原則は明文化されていない。
* **Vault 最新版との差分**：Vault の `public/it/ai/policy/AI向けMarkdown文書作成ルール.md`（2026-12-03 更新）は `docs/01.tips/write-markdown.md` の本文と一致しているが、`template/.agents/skills/aico-markdown-write/SKILL.md` は旧来の簡易チェックリスト（7 項目）のままである。
* **リネームのアップグレード挙動**：`installer/upgrade.py` は旧版で廃止された `aico-*` スキルを自動削除して新版へミラー差し替えするため、`aico-markdown-write` から `aico-write-markdown` への移行は既存仕組みで追従できる。
* **物理無効化の技術制約**：Codex / Antigravity は `.agents/skills/` を直接参照するため、物理無効化には `.agents/skills/<skill>/` の配置抑止・削除が必要である。導入先リポジトリには `template/` が存在しないため、オフラインかつ現行版のまま再有効化するには退避原本の保持が必要になる。
* **`doctor.py` と Runbook 等の依存**：`doctor.py` や `rebuild_indexes.py` は個別スキルの存在を必須チェックしておらず、`05.runbooks/` が 0 件のまま残っていればスキルを配置しなくてもエラーなく動作する。
* **独自サブエージェントの保護**：`docs/03.spec/08.adoption-and-migration.md` で、各ツール `agents/` 配下に導入先独自のサブエージェント定義（`worker-{high,middle,low}.*` 以外）を配置することはすでに許可・保護されている。

### 仮説

* 成果物ルールである `aico-write-markdown` は、ルール未整備プロジェクトでは導入するだけで出力品質を上げられる大きな価値がある一方、既存ルールを持つプロジェクトでは最も衝突しやすい。
* スキル別の細かいプロジェクト固有チューニングを `AGENTS.md` マーカー外へすべて書くと毎セッションのコンテキストを圧迫するため、スキル単位でオーバーレイを自動注入する方式が保守性とコンテキスト効率を両立できる。

## 議論・合意事項と理由

### 1. 優先順位の明確化（案 1）

* **合意内容**：規約・スキルの優先順位を以下の 3 段階として `AGENTS.md` および各スキルに明文化し、重複時は上位のみを適用して二重適用しない。
  1. **プロジェクト固有（最優先）**：`AGENTS.md` マーカー外・プロジェクト独自スキル・スキル別オーバーレイ
  2. **AIco 組み込み規約・スキル（既定）**：`optional_skills` で有効な標準スキル
  3. **個人（ユーザーレベル）設定・スキル（補完）**：プロジェクト・AIco 側で定めがない範囲に適用
* **採用理由**：導入先プロジェクトの既存ルールを尊重しつつ、チーム共有設定と個人設定の責務境界（`06.agent-and-skills.md`）とも整合するため。

### 2. オプショナルスキルの物理無効化と退避原本（案 2）

* **合意内容**：`aico-manifest.json` に `optional_skills` マップ（スキル名と 1 対 1 の `true` / `false`、既定はすべて `true`）を導入する。対象は以下の 6 スキルとする。
  * `aico-write-markdown`
  * `aico-ticket-pr`
  * `aico-create-runbook`
  * `aico-runbook-run`
  * `aico-archive`
  * `aico-feedback`
* **退避原本（経路 Y）**：上記 6 スキルの原本は `management/templates/optional-skills/<skill-name>.md`（`SKILL.md` 以外のファイル名）として保持し、`init` / `sync_agents` だけでオフラインかつ現行版のまま有効・無効を往復できるようにする。
* **採用理由**：
  * `aico-write-markdown` は成果物ルールであり、重複時にスキルファイル自体を除外できることが二重適用防止に確実であるため。
  * Runbook やアーカイブ等の不要なプロジェクトではオプトアウトによりスキル一覧のコンテキスト圧迫を抑えられるため。
  * 再有効化に `tools/aico.sh update` を要求すると意図しないバージョン追従を強制してしまうため、退避原本（経路 Y）を採る。
  * 代替スキル名までマニフェストへ持たせると `AGENTS.md` マーカー外との二重管理になりやすいため、マニフェストは配置制御（`true` / `false`）に責務を絞る。

### 3. `aico-write-markdown` のリネームと Vault 最新版反映

* **合意内容**：スキル名を `aico-markdown-write` から `aico-write-markdown` へ変更し、ルール縮小（案 3）は行わず Vault の最新 `public/it/ai/policy/AI向けMarkdown文書作成ルール.md` をベースに AIco 固有の技術要件（UTF-8/LF・H1 単一・コードブロック言語識別子・Mermaid 二重引用符・管理記録リンクと frontmatter 不変 ID）を統合して刷新する。
* **採用理由**：ルール未整備プロジェクトでは AIco 導入だけで出力品質を向上できる点が明確な価値であり、動詞先頭命名と `docs/01.tips/write-markdown.md` との一貫性も高まるため。

### 4. スキル別プロジェクト固有チューニング機構（オーバーレイ自動注入）

* **合意内容**：導入先が `management/custom/skills/<skill-name>.md` へプロジェクト固有の追記・上書きルールを配置すると、`sync_agents`（および `upgrade`）実行時に該当 `.agents/skills/<skill-name>/SKILL.md` の専用マーカー領域（`<!-- AICO:OVERRIDE:BEGIN -->` 〜 `<!-- AICO:OVERRIDE:END -->`）へ自動注入して各ツールへ同期する（案 2-A）。
* **モデル指定の扱い（案 M-1）**：レビュー等でワーカー段階を変えたい場合はオーバーレイで指定し、3 段階（`high` / `middle` / `low`）以外の特定モデルを使いたい場合は導入先独自のサブエージェント定義（保護領域）を配置してオーバーレイから委譲先として指定する。
* **採用理由**：未設定スキルは 1 行も増えずコンテキストを消費しない一方、設定したスキルでは起動時に 100% 確実に AI のコンテキストへ載る（実行時参照方式の読み忘れリスクを排除できる）。また、3 段階ワーカー方針を複雑化せずに任意モデル指定にも対応できる。

### 5. ADR 化とチケット分割方針

* **合意内容**：本設計判断を ADR 1 件として記録し、実装は以下の 2 チケットへ分割して進める。
  * **チケット 1**：`aico-write-markdown` リネーム＆Vault 最新版反映 ＋ 優先順位明文化 ＋ `optional_skills`（6 スキル・経路 Y）導入
  * **チケット 2**：スキル別プロジェクト固有オーバーレイ機構（`management/custom/skills/` からの `sync_agents` マーカー自動注入・`upgrade` / `doctor` 対応）

## 未決事項

なし（詳細仕様・マイグレーション細目は各チケットの計画・設計フェーズで確定する）。

## 関連

* ADR：[20261204-215304-adr-skill-customization-and-optional-skills.md](../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)
* チケット 1：[20261204-220008-ticket-optional-skills-and-write-markdown](../04.tickets/archived/20261204-220008-ticket-optional-skills-and-write-markdown/index.md)
* チケット 2：[20261204-220008-ticket-skill-project-override-overlay](../04.tickets/archived/20261204-220008-ticket-skill-project-override-overlay/index.md)
