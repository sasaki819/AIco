---
id: implementation-round1-009-write-back-splits-scalar-list-into-characters
title: 配列でない参照の値が、書き戻しと --followup-from で 1 文字ずつに分かれる
status: done
created: 2026-12-29 20:52:22
updated: 2026-12-29 23:17:40
severity: minor
reviewer: worker-high
---

# 配列でない参照の値が、書き戻しと --followup-from で 1 文字ずつに分かれる

## 対象

- `template/management/scripts/_lib/validation.py`：866 行・888 行（`sync_bidirectional_ref()`）
- `template/management/scripts/create_ticket.py`：141 行（`--followup-from`）
- `template/management/scripts/create_discussion.py`：80 行（`--followup-from`）
- 比較基点：`ecf430d`

## 指摘内容と根拠

配列の項目に単一の値が書かれた記録で、値が 1 文字ずつの配列に変わる問題は、`update_frontmatter.py` の対象の記録では直した（`plan.md` の判断ログ「壊れた配列（10）」）。  
相手の記録への書き戻しと `--followup-from` には、同じ問題が残っている。

### 再現

議事録に `tickets: 20261229-204846-ticket-a2` と書き、別のチケットへ `--add discussions=<議事録の ID>` を実行した。  
終了コードは `0` で、議事録は次のとおりになった。

```yaml
tickets:
  - 2
  - 0
  - 2
  - 6
  # （中略：元の ID が 1 文字ずつ、25 要素に分かれる）
  - 20261229-204846-ticket-a1
```

Runbook 実施記録の `followups` に単一の値を書き、`create_ticket.py --followup-from` を実行した場合も同じだった。

### 影響と根拠

- 原因は、文字列に `list()` を使うことである。変更前からあるが、同じ原因を片方だけ直した状態になっている。
- 元の ID が読み取れない形に変わる。書き戻しでは、操作した記録とは別の記録が変わるため、気づきにくい。
- 起きるのは、配列でない値が手で書かれた場合だけである。その記録は、`doctor.py` がすでに `ERROR` にしている。元の値は Git の履歴から戻せるため、`minor` とした。

### 直す案

- **案 1（推奨）**：`update_frontmatter.py` の `_ref_ids()` を `_lib/validation.py` へ移し、4 か所すべてで使う。弱点は、壊れた値が知らせずに配列へ直ることである。
- **案 2**：相手の記録の値が配列でない場合は、書き込む前に、ファイル名を示して停止する。`init.py --sync-refs` の動作とは揃うが、`update_frontmatter.py` の今の動作とは揃わない。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 同じ原因を片方だけ直した状態で、操作した記録とは別の記録が壊れるため、直す。
  - 案 1 を採る。単一の値を 1 つの ID として扱う処理を共通化し、4 か所で使う。壊れた値が知らせずに直ることは受け入れる。

## 修正内容

- **修正概要**：単一の値を 1 つの ID として扱う処理を、`_lib/validation.py` の `ref_ids()` に共通化した。参照の書き戻し（追加と削除）、`create_ticket.py` と `create_discussion.py` の `--followup-from`、`update_frontmatter.py` で使う。仕様書（`07.scripts.md` 2.3 節）に、扱いを書いた。
- **確認**：指摘の再現手順で、相手の記録にある単一の値が、1 つの ID のまま配列になった。4 か所のそれぞれを確かめる自動テストを加えた。わざと壊した写しで、テストが失敗することも確かめた。
- **関連コミット**：`fa66866`

## 独立再確認結果

- **結果**：解消（2026-12-29）
- **確認した方法**：
  - `ref_ids()` が、4 か所と `update_frontmatter.py` で使われていることを照合した。
  - 参照を書き込む 11 通りの操作（書き戻しの追加と削除、`create_adr.py` と `create_ticket.py` の参照の引数、`--followup-from`、`update_frontmatter.py`）を、単一の値・`null`・空の値・`""`・`~` のそれぞれで実行した。値が 1 文字ずつに分かれることも、失われることもなかった。
  - 単一の値を捨てる、書き戻しの削除だけを元に戻すなど、3 通りの壊し方を、自動テストが検出した。
  - スクリプトの全体から、同じ書き方の箇所を探した。書き込む処理には残っていない。`doctor.py` の相互参照の検査には残っているため、[implementation-round2-008](implementation-round2-008-doctor-splits-single-value-into-characters.md) に登録した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0（対象 `cda7b80`）
- **未確認事項**：Windows での実行
