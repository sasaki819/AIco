---
id: 20261230-181842-discussion-aico-non-interference-boundary-cleanup
title: AIco 管轄外資材への非干渉原則に沿った同期・検査・CLAUDE.md の見直し
status: done
created: 2026-12-30 18:18:42
updated: 2026-12-30 20:23:52
tickets:
  - 20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope
  - 20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence
adrs:
  - 20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence
---

# AIco 管轄外資材への非干渉原則に沿った同期・検査・CLAUDE.md の見直し

## 概要

AIco の基本ポリシーである「AIco 管轄資材以外（プロジェクト固有領域）へ干渉しない」原則に照らし、現行の仕様・実装および未対応チケットを横断点検した。  
導入先独自スキル（非 `aico-*`）の同期・削除・検査をすべて `aico-*` 限定へ戻すとともに、共存ファイルの改行コード保持、`GEMINI.md`・`.github/copilot-instructions.md` の存在警告撤廃、管理ルート配下の導入先任意領域の検査除外、および `CLAUDE.md` のマーカー共存管理へ方針を転換することで合意した。

## 背景

[20261229-161847-ticket-mirror-all-custom-skill-files](../04.tickets/20261229-161847-ticket-mirror-all-custom-skill-files/index.md) の着手時に、導入先が独自作成したスキルまで AIco がミラー同期・検査対象とする現行仕様そのものの妥当性を再確認する必要が生じた。  
ポリシー・仕様書・未対応チケット全 6 件・現行スクリプトおよびインストーラーを横断調査した結果、独自スキルへの介入を中心に、非干渉原則から逸脱した実装や派生チケットが積み上がっていたため、原則に沿ってクリーンな設計へ戻す方針を整理した。

## 確認した事実と仮説

### 確認した事実

- **ポリシーの非干渉原則**：[08.adoption-and-updates.md](../../docs/02.policy/08.adoption-and-updates.md) は「AIco 由来領域／プロジェクト固有領域／作業記録領域」の 3 区分分離と既存構成の保護を定め、[01.directory-and-naming.md](../../docs/03.spec/01.directory-and-naming.md) は導入先固有スキルをプロジェクト固有領域、共存ファイルのマーカー外は「文章・属性・改行コードを一切変更してはならない」と規定している。
- **独自スキル（非 `aico-*`）への非対称な全面介入**：`agents/`（`worker-{high,middle,low}.*` のみ同期）・`installer/install.py`・`installer/upgrade.py`（`aico-*` のみ操作）と異なり、`template/management/scripts/_lib/agents_sync.py` と `doctor.py` のみが非 `aico-*` 独自スキルを同期・文字コード変換・削除（同期先独自スキルの孤児削除およびツール無効化時の `.claude/skills/`・`.github/skills/` ツリー全体削除）・`scripts/` 混入禁止検査・`SKILL.md` 規約および frontmatter 検査・マーカー検査の対象としていた。
- **スキル以外で確認された管轄外への干渉（4 点）**：
  - `installer/install.py`・`installer/upgrade.py` が `AGENTS.md`・`.gitattributes` への追記・置換時に、マーカー外を含むファイル全体の CRLF を LF へ変換している。
  - `doctor.py` Category 3 が `GEMINI.md`・`.github/copilot-instructions.md` の存在自体を一律 `WARN` とし、`--strict` 失敗要因にしている。
  - `doctor.py` Category 6・7 が管理ルート配下の `*.md` を広く走査するため、導入先へ運用を委ねたチケット `artifacts/` や Runbook 添付物内の `.md` も検査対象になっている。
  - `CLAUDE.md` は `@AGENTS.md` 1 行のみの AIco 由来領域として強制されており、既存 `CLAUDE.md` があると導入・更新・同期・診断が `ERROR` で停止する。
  - なお、`template/CLAUDE.md` は `install.py`・`upgrade.py` からは参照されておらず、実配置は `sync_agents.py` に一元化されている。
- **4 ツールのコンテキストファイル共存挙動**：

| ツール | ツール既定ファイル | 既定ファイルがある所に `AGENTS.md` を追加したときの挙動 |
| :--- | :--- | :--- |
| **Codex** | `AGENTS.md`（上書き用：`AGENTS.override.md`） | ・`AGENTS.md` 自体が既定<br>・同一階層に `AGENTS.override.md` がある場合のみ `AGENTS.md` は無視される |
| **Antigravity** | `GEMINI.md` / `AGENTS.md` | 両方読み込まれる（排他されない） |
| **GitHub Copilot（VS Code）** | `.github/copilot-instructions.md` | 両方読み込まれて結合される（排他されない） |
| **Claude Code** | `CLAUDE.md`（個人用：`CLAUDE.local.md`） | ・`CLAUDE.md` または `CLAUDE.local.md` があると既定で `AGENTS.md` は無視される（排他）<br>・`CLAUDE.md` 内に `@AGENTS.md` を記述すれば、`AGENTS.md` と `CLAUDE.md` 本文の両方が読み込まれる<br>・ブロックレベルの HTML コメント（`<!-- ... -->`）は読み込み時に除去される |

- **未対応チケット全 6 件への影響**：
  - [20261229-161847-ticket-mirror-all-custom-skill-files](../04.tickets/20261229-161847-ticket-mirror-all-custom-skill-files/index.md)（独自スキル全面同期）と [20261229-135147-ticket-bundle-yaml-parser-for-skill-check](../04.tickets/20261229-135147-ticket-bundle-yaml-parser-for-skill-check/index.md)（独自スキル frontmatter 検査のための PyYAML 同梱）は、独自スキルへの介入を前提としており、非干渉原則へ戻せば不要となる。
  - 後者の中止により、[07.script-policy.md](../../docs/02.policy/07.script-policy.md) の「標準ライブラリのみ」原則も維持できる。
  - 残り 4 件（`20261229-115736-ticket-warn-stale-base-and-started-tickets`・`20261229-115736-ticket-fill-skill-procedure-gaps`・`20261223-050409-ticket-docs-rebase-index-conflict-guide`・`20261223-050409-ticket-dashboard-html-json-and-pages`）は管轄外干渉とは無関係であり維持する。

### 仮説・未確認事項

- Claude Code の実機において、`<!-- AICO:BEGIN -->` / `@AGENTS.md` / `<!-- AICO:END -->` 形式で `@AGENTS.md` が確実に展開されることは未確認であり、実装・検証時に実機確認を行う必要がある。
- 同一 `CLAUDE.md` 内に `@AGENTS.md` を 2 回記述した場合に Claude Code が重複排除する公式保証は確認できなかったため、二重記載を回避する設計が安全であるという前提を置く。

## 議論・合意事項と理由

### 合意 1：導入先独自スキル（非 `aico-*`）の完全非干渉化

- **内容**：`sync_agents.py`・`doctor.py` による同期・削除追従・ツール無効化時の削除・`scripts/` 混入禁止検査・`SKILL.md` 書式および frontmatter 検査・`AICO:OVERRIDE` マーカー検査をすべて `aico-*` スキル限定へ戻す。
- **撤去範囲**：直前チケットで追加した独自スキル読込不可時の退避処理（`plan.unsynced`）および関連テストを撤去する。
- **理由**：`agents/`（`worker-*` 限定）・`install.py`・`upgrade.py` と責務境界を一貫させ、導入先独自スキルの意図しない削除やバイナリ同期・PyYAML 同梱といった過剰な保守負担を解消するためである。
- **既存導入先への移行**：過去の同期で `.claude/skills/`・`.github/skills/` に残った非 `aico-*` スキルは自動削除せず、`tools/aico update` 時に一度だけ該当スキルを検出して各自管理へ移行する案内を出す（`doctor.py` の常時警告にはしない）。

### 合意 2：共存ファイルのマーカー外改行コード保持

- **内容**：`AGENTS.md`・`.gitattributes`（および新方式の `CLAUDE.md`）の追記・置換・除去時に、マーカー外の改行コードを変更せず保持する。
- **理由**：[01.directory-and-naming.md](../../docs/03.spec/01.directory-and-naming.md) の原則と実装・`08` 章仕様の矛盾を解消するためである。

### 合意 3：`GEMINI.md`・`.github/copilot-instructions.md` の存在一律 `WARN` 撤廃

- **内容**：`GEMINI.md` と `.github/copilot-instructions.md` は `AGENTS.md` と両方読み込まれて共存できるため、ファイル存在のみを理由とする `doctor.py` の `WARN` を撤廃する（共通規約の重複記載を避ける注意は文書側の運用案内に留める）。

### 合意 4：管理ルート配下の導入先任意領域を `doctor.py` 検査対象外へ

- **内容**：チケット配下の `artifacts/` や Runbook 添付物など、導入先へ運用を委ねた任意領域内の `.md` を `doctor.py` Category 6・7 の検査対象外とする。

### 合意 5：`CLAUDE.md` の `sync_agents.py` によるマーカー共存管理

検討した 3 案（案 1：マーカー共存、案 2：既存不干渉＋`@AGENTS.md` 行有無確認、案 3：現行の `@AGENTS.md` 1 行独占維持）を比較し、導入先から見た共存ファイルの一貫性（`AGENTS.md`・`.gitattributes`・`CLAUDE.md` すべてをマーカーで全自動管理）を重視して **案 1（`sync_agents.py` によるマーカー共存管理）** を採用する。  
案 3 は既存 `CLAUDE.md` を持つ導入先への導入障壁および非干渉原則との矛盾から不採用とした。

| ケース | 動作方針 |
| :--- | :--- |
| **未存在時（`claude` 有効）** | マーカー付き `@AGENTS.md` で新規作成する |
| **旧版 AIco 生成物（`@AGENTS.md` 1 行のみ）** | マーカー付き 3 行へ自動移行する |
| **既存独自 `CLAUDE.md`（マーカーなし）** | ・コードフェンス外に手書き `@AGENTS.md` がある場合は二重記載を避けて自動追記をスキップし案内する<br>・無い場合は既存本文と改行コードを保持したままマーカーブロックを追記する |
| **`claude` 無効化時** | ・マーカー外が空ならファイルごと削除する（0 バイト `CLAUDE.md` 残留による `AGENTS.md` スキップを防止）<br>・マーカー外に本文があればマーカーブロックと連結空行のみ除去して本文・改行コードを保持する<br>・マーカーを持たない独自 `CLAUDE.md` は保護する |
| **異常時（fail-closed）** | 非 UTF-8・マーカー破損・シンボリックリンク／ディレクトリ時は `ERROR` で停止する |

- **実機確認**：実装・検証時に Claude Code 実機でマーカー内 `@AGENTS.md` の展開動作を確認する。

### 合意 6：既存チケット整理と後続手順

- 独自スキル介入を前提としていた 2 チケット（`20261229-161847-ticket-mirror-all-custom-skill-files`・`20261229-135147-ticket-bundle-yaml-parser-for-skill-check`）は中止対象とし、本方針を ADR として記録したうえで新チケットを起票する。

## 未決事項

- 今回合意した 5 項目（独自スキル非干渉化・改行コード保持・`GEMINI.md` 等警告撤廃・任意領域検査除外・`CLAUDE.md` マーカー共存）を 1 チケットで実施するか、変更粒度に応じて分割起票するか。
- `tools/aico update` 時の既存独自スキルコピー移行案内の具体的な実装方式（マイグレーション／`upgrade.py` 出力／リリースノート）。
- `management/` 配下で `doctor.py` 検査対象外とする任意領域の厳密な除外範囲（`artifacts/`・Runbook 添付物・`management/custom/` 配下等）および `archive_record.py` のリンク書換時の非 UTF-8 扱い。
- Claude Code 実機での `<!-- AICO:BEGIN -->` 直下 `@AGENTS.md` の展開確認。

## 関連

- 関連 ADR（新規）：[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md)
- 関連 ADR（既存）：[20261204-215304-adr-skill-customization-and-optional-skills](../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)
- 起票したチケット 1：[20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope](../04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/index.md)
- 起票したチケット 2：[20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence](../04.tickets/20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence/index.md)
- 中止したチケット：[20261229-161847-ticket-mirror-all-custom-skill-files](../04.tickets/20261229-161847-ticket-mirror-all-custom-skill-files/index.md)
- 中止したチケット：[20261229-135147-ticket-bundle-yaml-parser-for-skill-check](../04.tickets/20261229-135147-ticket-bundle-yaml-parser-for-skill-check/index.md)
- 参照ポリシー：[08.adoption-and-updates.md](../../docs/02.policy/08.adoption-and-updates.md) / [06.agent-and-skills.md](../../docs/02.policy/06.agent-and-skills.md) / [07.script-policy.md](../../docs/02.policy/07.script-policy.md)
- 参照仕様書：[01.directory-and-naming.md](../../docs/03.spec/01.directory-and-naming.md) / [05.agent-config.md](../../docs/03.spec/05.agent-config.md) / [07.scripts.md](../../docs/03.spec/07.scripts.md) / [08.adoption-and-migration.md](../../docs/03.spec/08.adoption-and-migration.md)
