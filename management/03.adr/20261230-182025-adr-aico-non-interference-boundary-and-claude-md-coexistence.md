---
id: 20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence
title: AIco 管轄外資材への非干渉徹底（aico-* 限定同期・検査除外）と CLAUDE.md マーカー共存の採用
status: accepted
created: 2026-12-30 18:20:25
updated: 2026-12-30 20:23:52
superseded_by: null
discussions:
  - 20261230-181842-discussion-aico-non-interference-boundary-cleanup
tickets:
  - 20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope
  - 20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence
---

# AIco 管轄外資材への非干渉徹底（aico-* 限定同期・検査除外）と CLAUDE.md マーカー共存の採用

## 概要

AIco の基本柱である「AIco 管轄資材以外（プロジェクト固有領域）へ干渉しない」原則を全領域で徹底するため、スキル同期・削除・診断を `aico-*` 限定へ戻し、共存ファイルの改行コード保持・他ツール既定ファイルの存在警告撤廃・管理ルート任意領域の検査除外を行う。  
あわせて、`CLAUDE.md` を `@AGENTS.md` 1 行独占から `sync_agents.py` による `<!-- AICO:BEGIN -->` 〜 `<!-- AICO:END -->` マーカー共存管理へ改定する。

## 背景

導入先独自スキルの非 UTF-8 同期問題や YAML frontmatter 検査の厳密化（PyYAML 同梱）を検討する過程で、ポリシー（[08.adoption-and-updates.md](../../docs/02.policy/08.adoption-and-updates.md)）が掲げる 3 区分分離・非干渉原則に反し、`agents_sync.py` と `doctor.py` が導入先独自スキルや既存資材へ過剰介入していた構造が顕在化した。  
また、4 ツールの読み込み仕様を確認したところ、Antigravity（`GEMINI.md`）と GitHub Copilot（`.github/copilot-instructions.md`）は `AGENTS.md` と両方読み込んで共存できる一方、Claude Code は `CLAUDE.md` または個人の `CLAUDE.local.md` が存在すると既定で `AGENTS.md` をスキップする排他構造であった。  
そのため、既存 `CLAUDE.md` を壊さずに `@AGENTS.md` を共存させる仕組みへの統一が必要となった。

## 決定事項

以下の 5 方針を採用する。

### 1. 導入先独自スキル（非 `aico-*`）の完全非干渉化

- `sync_agents.py`（`_lib/agents_sync.py`）のミラー同期・孤児削除・空ディレクトリ掃除・ツール無効化時の削除対象を `aico-*` スキルのみに限定し、`.agents/skills/`・`.claude/skills/`・`.github/skills/` 配下の非 `aico-*` スキルには一切触れないこととする。
- `doctor.py` によるスキル配下 `scripts/` および禁止拡張子検査（Category 3）、`SKILL.md` 規約・エンコーディング・frontmatter 検査（Category 4）、`AICO:OVERRIDE` マーカー検査（Category 5）も `aico-*` スキル限定とする。
- 独自スキル読込不可時の退避処理（`plan.unsynced`）および関連テストは撤去する。
- 既存導入先で過去同期された `.claude/skills/`・`.github/skills/` 配下の非 `aico-*` コピーは自動削除せず、`tools/aico update` 時に一度だけ該当スキル名を検出して移行案内を出す（`doctor.py` の常時警告にはしない）。

### 2. 共存ファイルのマーカー外改行コード保持

- `AGENTS.md`・`.gitattributes`・`CLAUDE.md` の追記・置換・除去時に、マーカー外の既存文章・属性・改行コードを変更せず保持することとする。

### 3. `GEMINI.md`・`.github/copilot-instructions.md` の存在一律 `WARN` 撤廃

- 両ファイルは `AGENTS.md` と両方読み込まれて共存できるため、ファイル存在のみを理由とする `doctor.py` Category 3 の `WARN` を撤廃する（共通規約の重複記載を避ける運用指針はドキュメント側で案内する）。

### 4. 管理ルート配下の導入先任意領域を `doctor.py` 検査対象外へ

- 導入先へ運用を委ねているチケット `artifacts/` や Runbook 添付物等の任意領域にある `.md` ファイルを、`doctor.py` Category 6（文字コード・改行）および Category 7（リンク・Markdown 構造）の検査対象外とする。

### 5. `CLAUDE.md` の `sync_agents.py` によるマーカー共存管理

`CLAUDE.md` を AIco 由来領域（`@AGENTS.md` 1 行独占）から共存ファイルへ変更し、`sync_agents.py` で `<!-- AICO:BEGIN -->` / `@AGENTS.md` / `<!-- AICO:END -->` ブロックを管理する。

| ケース | 動作仕様 |
| :--- | :--- |
| **未存在時（`claude` 有効）** | マーカー付き `@AGENTS.md` で新規作成する |
| **旧版 AIco 生成物（`@AGENTS.md` 1 行のみ）** | マーカー付き 3 行へ自動移行する |
| **既存独自 `CLAUDE.md`（マーカーなし）** | ・コードフェンス外に `@AGENTS.md` 行が既にある場合は二重記載を避けて自動追記をスキップし案内する<br>・無い場合は既存本文と改行コードを保持したままマーカーブロックを追記する |
| **`claude` 無効化時** | ・マーカー外が空であればファイルごと削除する（0 バイト `CLAUDE.md` 残留による `AGENTS.md` スキップを防止）<br>・マーカー外に本文があればマーカーブロックと連結空行のみ除去して本文と改行コードを保持する<br>・マーカーを持たない独自 `CLAUDE.md` は触らず保護する |
| **異常時（fail-closed）** | 非 UTF-8・マーカー破損・シンボリックリンク／ディレクトリ時は `ERROR` で停止する |

## 採用理由

- **全領域での責務境界一貫性**：`AGENTS.md`・`.gitattributes`・`agents/`（`worker-*` 限定）・`install.py`・`upgrade.py` と同様に、「AIco 管轄分のみ管理し導入先資産には触れない」原則へ統一できる。
- **標準ライブラリのみ原則の維持と保守コスト削減**：独自スキルを同期・検査対象から外すことで、非 UTF-8・バイナリ・symlink・実行権限・PyYAML 同梱といった管轄外の保守負担を根本から解消できる。
- **共存モデルの一貫性と無痛導入**：`CLAUDE.md` をマーカー共存化することで、既存 `CLAUDE.md` を持つ導入先でも退避エラーや手動追記なしで導入でき、`CLAUDE.local.md` による `AGENTS.md` スキップも防げる。
- **既存資産の安全性**：独自スキル同期の廃止時に同期先の旧コピーを自動削除せずアップグレード時案内にとどめることで、導入先の手動編集や運用中スキルを破壊しない。

## 採用しなかった案

- **独自スキルのバイナリ透過ミラー同期＋PyYAML 同梱の継続**：導入先独自スキルの内部構成（画像・Shift_JIS・実行権限・symlink・複雑な YAML）を AIco が永続保守する構造になり、同期先の独自スキル誤削除リスクと標準ライブラリのみ原則の逸脱を招くため却下した。
- **マニフェストによる独自スキル同期モード切替（全同期／`aico-*` 限定）**：両モードの実装・テスト・診断を二重保守するコストが高く、AIco の最小構成方針に反するため却下した。
- **`CLAUDE.md` の現行維持（`@AGENTS.md` 1 行独占）**：既存 `CLAUDE.md` を持つ導入先への導入障壁となり、`GEMINI.md`・`.github/copilot-instructions.md` 許容方針とも非対称になるため却下した。
- **`CLAUDE.md` のマーカーなし最小干渉（既存不干渉＋`@AGENTS.md` 行有無確認のみ）**：構造は最も簡潔だが、既存 `CLAUDE.md` がある初回導入時に手動 1 行追記が必要になり、共存ファイル全体の全自動モデルが崩れるため不採用とした。
- **`CLAUDE.md` の `claude` 無効化時に空ファイルを削除せず残す案**：0 バイトの `CLAUDE.md` がリポジトリルートに残留し、Claude Code の排他仕様により `AGENTS.md` 読み込みを阻害するリスクがあるため却下した。

## 影響と見直し条件

### 影響

- **変更対象**：対象は `docs/02.policy/`（`06`, `07`）・`docs/03.spec/`（`01`, `05`, `06`, `07`, `08`）・`docs/04.user-guide/`・`template/management/01.manual/`・`template/management/scripts/`（`_lib/agents_sync.py`, `_lib/markers.py`, `sync_agents.py`, `doctor.py` 等）・`installer/`（`install.py`, `upgrade.py`, マイグレーション）・`tests/` である。
- **破壊的変更と移行**：既存導入先で `.agents/skills/` の独自スキル自動同期を利用していた場合は同期対象外となるため、アップグレード時の移行案内および SemVer に沿った版管理が必要となる。
- **既存チケット整理**：[20261229-161847-ticket-mirror-all-custom-skill-files](../04.tickets/20261229-161847-ticket-mirror-all-custom-skill-files/index.md) および [20261229-135147-ticket-bundle-yaml-parser-for-skill-check](../04.tickets/20261229-135147-ticket-bundle-yaml-parser-for-skill-check/index.md) を中止し、本 ADR に基づく新チケットを起票する。

### 見直し条件

- Claude Code 実機検証で `<!-- AICO:BEGIN -->` 直下の `@AGENTS.md` が正しく展開されないことが判明した場合は、`CLAUDE.md` の共存方式（マーカーなし最小干渉等）を見直す。
- 将来 Claude Code が `CLAUDE.local.md` 共存時も含め `AGENTS.md` を無条件で読み込む仕様へ変わり、`CLAUDE.md` による仲介が不要になった場合は、`CLAUDE.md` 管理自体の廃止を検討する。

## 関連

- 議事録：[20261230-181842-discussion-aico-non-interference-boundary-cleanup.md](../02.discussions/20261230-181842-discussion-aico-non-interference-boundary-cleanup.md)
- 関連 ADR：[20261204-215304-adr-skill-customization-and-optional-skills.md](20261204-215304-adr-skill-customization-and-optional-skills.md)
- 起票したチケット：[20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope](../04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/index.md) / [20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence](../04.tickets/20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence/index.md)
- 中止したチケット：[20261229-161847-ticket-mirror-all-custom-skill-files](../04.tickets/20261229-161847-ticket-mirror-all-custom-skill-files/index.md) / [20261229-135147-ticket-bundle-yaml-parser-for-skill-check](../04.tickets/20261229-135147-ticket-bundle-yaml-parser-for-skill-check/index.md)
- 関連ポリシー：[06. エージェント・スキル方針](../../docs/02.policy/06.agent-and-skills.md) / [07. スクリプト方針](../../docs/02.policy/07.script-policy.md) / [08. 導入・カスタマイズ・更新方針](../../docs/02.policy/08.adoption-and-updates.md)
