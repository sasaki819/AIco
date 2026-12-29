---
id: implementation-round2-011-install-rejects-claude-md-without-final-newline
title: install.py が、末尾に改行のない CLAUDE.md を「独自記述が含まれている」として止める
status: open
created: 2026-12-29 23:17:40
updated: 2026-12-29 23:17:40
severity: minor
reviewer: worker-high
---

# install.py が、末尾に改行のない CLAUDE.md を「独自記述が含まれている」として止める

## 対象

- `installer/install.py`：672〜677 行（`CLAUDE.md` の確認）
- `docs/03.spec/08.adoption-and-migration.md`：119 行
- 比較基点：`2b93cad`（`ecf430d` から変わっていない箇所）

## 指摘内容と根拠

導入先の `CLAUDE.md` が `@AGENTS.md` だけでも、末尾に改行がないか、空行が続くと、`install.py` は独自記述があると表示して停止する。  
不具合 20 で直した「原因と違う理由を表示する」問題と、同じ種類のものである。

### 再現

| `CLAUDE.md` の内容 | `install.py` | `upgrade.py`・`sync_agents.py` |
| :--- | :--- | :--- |
| `@AGENTS.md` と改行（LF か CRLF） | 導入する | 受け付ける |
| `@AGENTS.md`（末尾に改行なし） | 「'@AGENTS.md' 以外の独自記述が含まれています」と表示し、終了コード `1` | 受け付け、正しい形に直す |
| `@AGENTS.md` の後に空行 | 同上 | 同上 |

### 影響と根拠

- 仕様書は、`CLAUDE.md` が「`@AGENTS.md` 以外の独自記述を持つ場合」に停止するとする。この 2 つの場合に、独自記述はない。
- `upgrade.py` と `sync_agents.py` は前後の空白を除いて比べ、`install.py` だけが完全に一致することを求める。
- 今回の修正で生じた問題ではなく、不具合 20 の表の 3 つの場合にも含まれない。どのファイルも変わらず、案内どおりに `CLAUDE.md` を削除すれば導入できる。このため `minor` とした。

### 直す案

どの案も、写しでは試していない。

- **案 1（推奨）**：`install.py` も、前後の空白を除いて `@AGENTS.md` と比べる。変更は 1 行で済む。`init.py` が、後で正しい形に直す。弱点は、チケットの範囲がさらに広がることである。
- **案 2**：別のチケットで直すか、見送る。導入できない状態にはならないため、急ぐ必要はない。

## 採否判断（人間選別）

<!-- 採用（in-progress）または見送り（cancelled）の判断と理由を記録する -->

## 修正内容

<!-- 実施した修正の概要と関連コミットを記録する -->

## 独立再確認結果

<!-- 独立コンテキストでの再確認結果、実行環境、未確認事項を記録する -->
