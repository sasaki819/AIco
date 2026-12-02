# 作業計画

## 合意した仕様

### 1. ファイル構成（`docs/01.tips/` 配下の 3 ファイル）

| ファイル | 役割 | 主な変更内容 |
| :--- | :--- | :--- |
| `docs/01.tips/ai-agent-tips.md` | 実践のコツと厳選 Top5 の入口ガイド | ・冒頭で 3 ファイルの全体像と位置づけを示し、現行「3分野」の齟齬を解消する<br>・「コツ」配下に旧「作文系」の考え方（スキル化の理由・配置手順・`aico-markdown-write` との違い）を移動する<br>・「コツ」内の指示文例（プロンプト例）を `text` コードブロックとしてコピペ可能にする<br>・「AGENTS.mdおすすめ設定」は厳選 Top5 のみ（`markdown` コードブロック）を残し、`recommended-agents-md.md` へリンクする |
| `docs/01.tips/recommended-agents-md.md` | `AGENTS.md` おすすめ設定のコピペ用ガイド（新規） | ・冒頭に使い方と主要 4 ツール（Claude Code / Codex / Antigravity / GitHub Copilot）のユーザーレベル配置先目安表を置く<br>・そのまま貼れるフルセットの `markdown` コードブロック（共通前提・コミュニケーション・安全［新設］・作業の進め方［Top5 の抜け補完］・ドキュメント/Markdown 作成［実設定行のみ］）を配置する<br>・「環境」セクションは環境ごとに書き換える前提の記載例ブロックとして別提示する（Vault `private/` 固有の個人設定は持ち込まない） |
| `docs/01.tips/write-markdown.md` | Markdown 作成スキルの原本 | ・ファイル名および frontmatter の `name: write-markdown` を維持する<br>・Vault `public/it/ai/policy/AI向けMarkdown文書作成ルール.md`（2026-12-03 01:07 更新版）の `description` および本文へ更新する<br>・Vault 固有の frontmatter（`created`・`updated`・`last_checked`・`tags`）は除外する |

### 2. 文体・品質規約

* `ai-agent-tips.md` および `recommended-agents-md.md` は案内文書として敬体（です・ます調）ベースに統一する（表・箇条書き内のみ常体は可、コピペ用コードブロック内は AI 向けの常体・指示調で統一する）。
* UTF-8（BOM なし）・LF 改行・ハード改行（段落内改行の末尾スペース 2 個）・見出し階層・コードブロック言語指定・禁止語なし（`正本`・`非侵襲`）・相対リンク整合を満たす。

### 3. 対象外

* `README.md` の変更（既存の入口 1 行リンク `docs/01.tips/ai-agent-tips.md` を維持する）。
* `docs/02.policy/`・`docs/03.spec/`・`docs/04.user-guide/`・`template/`・`installer/` の変更（`docs/01.tips/` は 3 層外の任意の参考資料のため設計・仕様書更新は不要）。

## ステップ一覧

* [x] ステップ 1：`docs/01.tips/write-markdown.md` を Vault の `AI向けMarkdown文書作成ルール.md`（2026-12-03 01:07 版）で更新する（`name: write-markdown` 維持、Vault 固有 frontmatter 除外）
* [x] ステップ 2：`docs/01.tips/recommended-agents-md.md` を新規作成する（使い方・ツール別配置先表・フルセットのコピペ用コードブロック・環境記載例ブロック）
* [x] ステップ 3：`docs/01.tips/ai-agent-tips.md` を刷新する（3 ファイル構成の案内、コツのプロンプト例コードブロック化、旧「作文系」の考え方をコツ配下へ移動、AGENTS.md 設定は Top5 コピペブロックのみ＋導線整理）
* [x] ステップ 4：検証（既存自動テスト `python3 -m unittest discover -s tests -v`、`doctor.py`、および `docs/01.tips/` 全ファイルへの Markdown 構造・ハード改行・リンク・文字コードチェック）を実施する

## 検証方針

* **自動テスト**：`python3 -m unittest discover -s tests -v` を実行し全件通過を確認する。
* **整合診断**：`uv run management/scripts/doctor.py --json` を実行しエラー・警告がないことを確認する。
* **対象ドキュメント品質確認**：`tests/test_user_guide.py` 相当の検査ロジック（UTF-8/LF、制御文字なし、禁止語なし、見出し・コードブロック構造、ハード改行、相対リンク解決）を `docs/01.tips/` 全 3 ファイルに対して実行する。
* **内容照合**：`write-markdown.md` と Vault `2026-12-03 01:07` 版の差分が frontmatter 調整のみであること、および `ai-agent-tips.md` の Top5 と `recommended-agents-md.md` に抜け漏れや矛盾がないことを目視確認する。

## 判断ログ

* **新ファイル名**：`docs/01.tips/recommended-agents-md.md` を採用（既存見出し「AGENTS.mdおすすめ設定」と直感的に対応するため）。
* **コツ内の指示文例**：`text` コードブロックとして独立させ、GitHub 上で 1 クリックコピーできるようにする。
* **`README.md` の扱い**：入口 1 行（`docs/01.tips/ai-agent-tips.md`）を維持し、`ai-agent-tips.md` から他 2 ファイルへ辿る構成とする。
* **設計フェーズのスキップ**：`docs/01.tips/` は 3 層外の任意参考資料でありシステム仕様書・設計書の変更がないため、`design` フェーズをスキップし `implementation / working` へ直接進行する。
