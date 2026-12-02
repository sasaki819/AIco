---
id: implementation-round1-002-punctuation-inconsistency-in-snippets
title: コピペ用スニペット内の文末句点の不統一
status: done
created: 2026-12-03 01:44:38
updated: 2026-12-03 02:00:55
severity: minor
reviewer: worker-middle
---

# コピペ用スニペット内の文末句点の不統一

## 対象

* ファイル：`docs/01.tips/recommended-agents-md.md`（L63〜L64）、`docs/01.tips/ai-agent-tips.md`（L71、比較対象：L27・L56・L67・L78・L85）
* 比較基点：`6411b63`

## 指摘内容と根拠

* `recommended-agents-md.md` L63〜L64 で、隣接する 2 行の末尾が ``スキル`<スキル名>`を開始します``（句点なし）と ``スキル`<スキル名>`を終了します。``（句点あり）で不揃いになっている。
* `ai-agent-tips.md` の `text` プロンプト例 6 件のうち、L71（`これとこれは今後のために覚えておいて。`）のみ末尾に句点が付いており、他の 5 件と表記が揺れている。
* **修正案**：`recommended-agents-md.md` L63〜L64 は両行の句点有無を揃え、`ai-agent-tips.md` L71 は他 5 件に合わせて句点を揃える。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`）
* **理由**：スニペット内の文末句点有無を揃えて表記の一貫性を高めるため（スキル開始/終了メッセージ・プロンプト例とも句点なしへ統一）。

## 修正内容

* `docs/01.tips/recommended-agents-md.md` のスキル終了メッセージ末尾の句点を削除し、開始メッセージと句点なしで統一した。
* `docs/01.tips/ai-agent-tips.md` のプロンプト例「これとこれは今後のために覚えておいて」末尾の句点を削除し、他の 5 件と句点なしで統一した。
* 関連コミット：未コミット（作業ツリー上で修正済み）

## 独立再確認結果

* **判定**：解消（`done`）
* **確認内容**：`docs/01.tips/recommended-agents-md.md` L63〜L64 および `docs/01.tips/ai-agent-tips.md` のプロンプト例全 6 件（L27・L56・L68・L74・L82・L90）がいずれも末尾句点なしで統一されていることを実物照合で確認した。
* **実行環境**：Ubuntu Linux / Python 3.13.18 / `uv`（自動テスト 38/38 OK、`doctor.py` 9/9 OK）
* **未確認事項**：GitHub / IDE 上での実機レンダリング目視確認
