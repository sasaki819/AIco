---
id: implementation-round1-003-tips-note-line-break-per-sentence
title: 注釈行で2文が1行に連結されている
status: done
created: 2026-12-03 01:44:38
updated: 2026-12-03 02:00:55
severity: minor
reviewer: worker-middle
---

# 注釈行で2文が1行に連結されている

## 対象

* ファイル：`docs/01.tips/ai-agent-tips.md`（L106）
* 比較基点：`6411b63`

## 指摘内容と根拠

* 注釈行 L106 が 2 文を 1 行に連結しており、`docs/01.tips/write-markdown.md` L34（1 文 1 義・1 文 1 行改行）および L71（段落内ハード改行）の方針から外れている。
* 同ファイル内の他の複数文段落はいずれも 1 文ごとにハード改行されており、`write-markdown.md` を案内する直下の注釈のみ不整合になっている。
* **修正案**：L106 の 1 文目末尾に半角スペース 2 個を付けて改行し、2 文目を次行へ分ける。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`）
* **理由**：案内している `write-markdown.md` の 1 文 1 行ハード改行ルールと本文の整合を取るため。

## 修正内容

* `docs/01.tips/ai-agent-tips.md` の注釈行について、1 文目末尾へ半角スペース 2 個を付けて改行し 1 文 1 行のハード改行へ修正した。
* 関連コミット：未コミット（作業ツリー上で修正済み）

## 独立再確認結果

* **判定**：解消（`done`）
* **確認内容**：`docs/01.tips/ai-agent-tips.md` L111〜L112 を実物照合し、1 文目末尾の半角スペース 2 個によるハード改行と 2 文目の次行分離が規約どおり反映されていることを確認した。
* **実行環境**：Ubuntu Linux / Python 3.13.18 / `uv`（自動テスト 38/38 OK、`doctor.py` 9/9 OK）
* **未確認事項**：GitHub / IDE 上での実機レンダリング目視確認
