---
id: planning-round1-005-impact-analysis-doc-refs-and-archive-spec
title: 調査メモの仕様書変更対象に行番号ずれ・記載漏れがあり archive_record.py 変更が欠落している
status: done
created: 2026-12-30 22:44:49
updated: 2026-12-30 23:23:08
severity: minor
reviewer: worker-high
---

# 調査メモの仕様書変更対象に行番号ずれ・記載漏れがあり archive_record.py 変更が欠落している

## 対象

<!-- 対象ファイル・行範囲・比較基点を記載する -->

- `management/04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/plan.md`（L35）
- `management/04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/notes/001-impact-analysis.md`（L52-57）
- `docs/02.policy/06.agent-and-skills.md`（L40, L49）
- `docs/03.spec/01.directory-and-naming.md`（L26, L31, L108-109）
- `docs/03.spec/02.records-and-templates.md`（L32, L208-209, L240）
- `docs/03.spec/05.agent-config.md`（L55, L70, L76-77, L82-84）
- `docs/03.spec/06.skills.md`（L17, L26, L86）
- `docs/03.spec/07.scripts.md`（L37, L334, L344, L355-356, L361, L502-506, L521, L525-526, L590）
- `docs/03.spec/08.adoption-and-migration.md`（L177-178, L252, L266, L268, L284）
- 比較基点：`4f9e40a`（チケット配下の未コミット `plan.md` および `notes/001-impact-analysis.md` を対象）

## 指摘内容と根拠

<!-- 問題点と仕様・実物に基づく根拠を記載する -->

`notes/001-impact-analysis.md` 第 3 節のドキュメント変更対象一覧に、重要な変更箇所の漏れおよび多数の行番号ずれがある。

1. **`archive_record.py` の仕様変更とトレードオフの欠落**：  
   `plan.md` L31 は `_lib/markdown_links.py` で任意領域（`artifacts/`・Runbook 添付物等）を書換対象外とする方針を掲げているが、`docs/03.spec/07.scripts.md` L334（「管理ルート配下の被参照リンク」）および L344（「移動対象自身（フォルダ配下の全 Markdown を含む）の内部から外部へ向かう相対リンクの階層補正」）が変更対象から漏れている。  
   任意領域内のリンクはアーカイブ時に自動追従しないトレードオフも含め、`07.scripts.md`（L334, L344）および `02.records-and-templates.md`（L208-209, L240 周辺）への反映要否を整理すべきである。  
   また、`plan.md` ステップ 1 には `notes/001-impact-analysis.md` L55 に挙げられている `docs/03.spec/02.records-and-templates.md` が記載されておらず、整合していない。

2. **行番号のずれと漏れ（実物照合結果）**：  

| 文書 | 調査メモの記載 | 実物で更新が必要な箇所・差異 |
| :--- | :--- | :--- |
| `docs/03.spec/07.scripts.md` | L40, L369, L382-383, L386, L522-526, L536, L538, L542-543, L590 | ・L40 はディレクトリ図、L369/L382-383/L386 は `_lib/references.py`、L536/L538/L542-543 は退避原本修復案内（T1 非対象）<br>・実対象は L37（`.agents/skills/` スクリプト禁止）・L334/L344（`archive_record.py`）・L355-356/L361（`sync_agents.py`）・L502-506（`doctor.py` Category 3〜7 表）・L521（`SKILL.md \| 4`）・L525-526・L590 |
| `docs/03.spec/01.directory-and-naming.md` | L21, L24, L29, L108-109, L118 | ・L21（`CLAUDE.md`）は T2 範囲、L24/L29 は `agents/`、L118 は `AICO:BEGIN` 行<br>・実対象は L26・L31（`.claude/skills/`・`.github/skills/` 同期先コメント）および L108-109 |
| `docs/03.spec/02.records-and-templates.md` | L33 | L33 は空行で、L32（全管理ファイルの UTF-8/LF 規約）および L208-209/L240 周辺が実対象 |
| `docs/03.spec/05.agent-config.md` | L20, L23, L48, L51, L55, L61, L67-68, L73-75 | ・L23/L51/L68/L73 は空行、L20 は Codex、L48 は選択 UI、L61 は原本一元配置<br>・実対象は L55・L70・L76-77・L82-84（必要に応じ L18・L21 の同期先表記も `aico-*` 限定化） |
| `docs/03.spec/06.skills.md` | L18, L27, L86 | L18 は命名規則、L27 は空行であり、実対象は L17・L26・L86 |
| `docs/03.spec/08.adoption-and-migration.md` | L173-174, L252, L256-267, L283-284 | ・L173-174 は導入文、L256-263 は Step 3 マイグレーション、L283 は `init.py` テスト仕様<br>・実対象は L177-178・L252・L266・L268（移行案内仕様追記）・L284（5.4 節 `upgrade.py` テスト仕様） |
| `docs/02.policy/06.agent-and-skills.md` | L40, L50-56 | L49（原本集約文）が抜けており、L50 は同期先直接編集禁止文 |

なお、`docs/04.user-guide/04.user-guide.md` L228 および `template/management/01.manual/04.user-guide.md` L228 は実物と一致している。  
また、`docs/03.spec/08.adoption-and-migration.md` へ `cur_t <= (0, 5, 1) < tgt_t` 移行案内の仕様追記を明記すると実装・検証の追跡性が向上する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-30 人間承認）
- **理由**：仕様書変更箇所の行番号と `archive_record.py` の任意領域リンク非追従仕様を正確に揃え、後続設計・実装の抜け漏れを防ぐため。

## 修正内容

- `notes/001-impact-analysis.md` 第 3 節の仕様書行番号をすべて実物どおりに修正し、`plan.md` 第 4 節・ステップ 1 へ `docs/03.spec/02.records-and-templates.md`・`07.scripts.md`（L334, L344：`archive_record.py` の任意領域内リンク非追従トレードオフ）・`08.adoption-and-migration.md`（移行案内仕様）を明記した（作業ツリー上・未コミット）。
- 再確認差し戻しへの追記：`notes/001-impact-analysis.md` 第 3 節について `07.scripts.md`（L355-358）・`05.agent-config.md`（L19, L22）・`02.records-and-templates.md`（L34, L208-209, L238-239）を実物行番号へ補正した（作業ツリー上・未コミット）。

## 独立再確認結果

- **判定**：差し戻し（`status: in-progress` 維持、2026-12-30）
- **解消済みの点**：
  - `archive_record.py` の変更仕様（`07.scripts.md` L334, L344）と任意領域内リンク非追従トレードオフ、`plan.md` ステップ 1 への `02.records-and-templates.md` 追加は反映されている。
  - `docs/02.policy/06.agent-and-skills.md`（L40, L49-56）、`07.script-policy.md`（L36-37）、`docs/03.spec/01.directory-and-naming.md`（L26, L31, L108-109）、`06.skills.md`（L17, L26, L86）、`08.adoption-and-migration.md`（L177-178, L252, L266, L268, L284）、`04.user-guide.md`（L228）の行番号は実物と一致している。
- **差し戻し理由**：
  - `notes/001-impact-analysis.md` 第 3 節の `docs/03.spec/07.scripts.md` に、L355-356 直後の **L357-358**（全スキルミラー同期および独自スキル `SKILL.md` 読込不可警告）が欠落している。
  - `docs/03.spec/05.agent-config.md` の記載行番号 **L18, L21** は表区切り線と Antigravity 行であり、同期先ツール行の正値は **L19（Claude Code）・L22（GitHub Copilot）** である。
  - `docs/03.spec/02.records-and-templates.md` の記載行番号 **L32** は見出し行（`## 2. YAML frontmatter 共通規約`）であり、UTF-8/LF 規約本文は **L34** である（Runbook 添付物の記載は L240 周辺ではなく **L238-239**）。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・静的実物照合）
- **未確認事項**：計画再確認のため実装・自動テスト（Linux / Windows 11）・`tools/aico doctor --strict`・AI ツール実機動作確認は未実施。`plan.md` および `notes/001-impact-analysis.md` はコミット前の作業ツリー差分（`4f9e40a` 基点）。

- **判定（2026-12-30・round2 再確認）**：解消（`status: done` へ更新）
- **確認内容**：
  - `notes/001-impact-analysis.md` 第 3 節で差し戻し対象 3 点（`docs/03.spec/07.scripts.md` L355-358、`docs/03.spec/05.agent-config.md` L19・L22、`docs/03.spec/02.records-and-templates.md` L34・L208-209・L238-239）がすべて実物の行番号と一致することを確認した。
  - 併記されているその他ポリシー・仕様書・ユーザーガイド（`docs/02.policy/06`・`07`、`docs/03.spec/01`・`06`・`08`、`docs/04.user-guide/04.user-guide.md`、`template/management/01.manual/04.user-guide.md`）の行番号も実物と一致することを確認した。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・静的実物照合）
- **未確認事項**：計画再確認のため実装・自動テスト（Linux / Windows 11）・`tools/aico doctor --strict`・AI ツール実機動作確認は未実施であり、`plan.md` および `notes/001-impact-analysis.md` はコミット前の作業ツリー差分（`4f9e40a` 基点）である。
