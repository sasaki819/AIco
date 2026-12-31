---
id: implementation-round1-003-spec-heading-and-aico-symlink-scope-overstatement
title: 仕様書 05 の旧見出し残存と aico-* シンボリックリンク検知範囲の記述過大がある
status: done
created: 2026-12-31 01:02:03
updated: 2026-12-31 02:03:20
severity: minor
reviewer: worker-high
---

# 仕様書 05 の旧見出し残存と aico-* シンボリックリンク検知範囲の記述過大がある

## 対象

- `docs/03.spec/05.agent-config.md`（L52, L55, L70, L84）
- `docs/03.spec/07.scripts.md`（L502）
- 比較基点：`4f9e40a`（作業ツリー上の未コミット差分を対象）

## 指摘内容と根拠

仕様書の更新箇所に、以下の 2 点の記述不整合がある。

1. **旧見出し「重複管理の禁止」の残存**：  
   `docs/03.spec/05.agent-config.md` L52 の見出しが `### 2.2. \`CLAUDE.md\` および重複管理の禁止` のままであり、直下の L55「他コンテキストファイルとの共存と重複回避」（`GEMINI.md` や `.github/copilot-instructions.md` の共存許容・共通規約重複記載回避）とトーンが一致していない。
2. **`aico-*` 配下シンボリックリンク検知範囲の記述過大**：  
   `docs/03.spec/05.agent-config.md` L70・L84 および `docs/03.spec/07.scripts.md` L502 では「`aico-*` 配下のシンボリックリンク異常はエラーとして検知」「`aico-*` 配下読込不可／シンボリックリンク異常」と包括的に記述している。  
   一方で、`plan.md` 第 1 節および実実装（`doctor.py` Cat 3 L554-571・Cat 4 L778・`agents_sync.py` L827）がエラー検知するのは `scripts`・禁止拡張子（`.py`/`.sh`/`.bat`/`.ps1`）・トップレベル `SKILL.md` のシンボリックリンクのみである。  
   Linux 一時ディレクトリで `.agents/skills/aico-review/references/link.md` に破損シンボリックリンクを配置して `doctor.py --all-checks --json` を実行したところ、無報告で通過することを確認した。

推奨修正：

- `docs/03.spec/05.agent-config.md` L52 の見出しを `### 2.2. \`CLAUDE.md\` および他コンテキストファイルとの共存` 等へ更新すること。
- `docs/03.spec/05.agent-config.md` L70・L84 および `docs/03.spec/07.scripts.md` L502 の表記を、`scripts`・禁止拡張子・`SKILL.md` のシンボリックリンク異常に限定して実実装と一致させること（全シンボリックリンク検知が意図であれば実装側を拡張すること）。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-31 人間承認）
- **理由**：仕様書の見出しトーンと `aico-*` シンボリックリンク検知範囲の記述を実実装と完全に一致させるため。

## 修正内容

- `docs/03.spec/05.agent-config.md` の見出し 2.2 を `### 2.2. \`CLAUDE.md\` および他コンテキストファイルとの共存` へ更新した。
- `docs/03.spec/05.agent-config.md`（第 3.1 節・第 3.2 節）および `docs/03.spec/07.scripts.md`（第 5.3 節 Category 4）の `aico-*` 配下シンボリックリンク検知範囲を、実実装と一致する `scripts`・禁止拡張子（`.py`/`.sh`/`.bat`/`.ps1`）・トップレベル `SKILL.md` のシンボリックリンク異常へ限定した。
- 関連コミット：未コミット（作業ツリー上の修正、`implementation-round1-003` 対応）

## 独立再確認結果

- **判定**：解消（`status: done`、2026-12-31 再確認）
- **確認内容**：
  - `docs/03.spec/05.agent-config.md` L52 の見出しが `### 2.2. \`CLAUDE.md\` および他コンテキストファイルとの共存` へ更新され、L55 の共存・重複回避記述と整合していることを確認した（`docs/`・`template/`・`tests/`・`installer/` で「重複管理の禁止」残存 0 件）。
  - `docs/03.spec/05.agent-config.md` L70・L84 および `docs/03.spec/07.scripts.md` L502 の表記が、`scripts`・禁止拡張子（`.py`/`.sh`/`.bat`/`.ps1`）・トップレベル `SKILL.md` のシンボリックリンク異常に限定され、実実装と一致していることを確認した。
- **備考（別件の新規指摘）**：対象行外の `docs/03.spec/07.scripts.md` L353・L520 にもシンボリックリンク異常の振分け・検知範囲に関する記述不整合が残存していたため、次ラウンドの新規指摘として別途登録した。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・実物照合＋最小再現＋関連単体テスト 79 件通過）
- **未確認事項**：全自動テストスイート・Windows 11（管理者／通常権限）実機テスト・Windows ジャンクション（`Path.is_junction`）挙動・`tools/aico doctor --strict`・各 AI ツール実機動作確認は未実施（修正差分は未コミット・`4f9e40a` 基点）
