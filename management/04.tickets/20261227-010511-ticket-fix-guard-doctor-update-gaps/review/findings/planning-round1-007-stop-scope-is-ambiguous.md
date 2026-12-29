---
id: planning-round1-007-stop-scope-is-ambiguous
title: 不正な `integration_branch` で停止する範囲に、`init.py`・`ticket_status.py`・`--base` の扱いがない
status: done
created: 2026-12-29 13:12:19
updated: 2026-12-29 14:01:57
severity: minor
reviewer: worker-high
---

# 不正な `integration_branch` で停止する範囲に、`init.py`・`ticket_status.py`・`--base` の扱いがない

## 対象

- `plan.md:37-41`（2.3 節）、`plan.md:162`（検証方針の 5・6）
- `template/management/scripts/ticket_status.py:79`、`update_changed_files.py:86`、`init.py`
- `docs/03.spec/07.scripts.md` 2.3 節（変更系スクリプトに `init.py` を含める）
- 比較基点：`54cfce6 (+uncommitted)`

## 指摘内容と根拠

- **`init.py`**：計画は、`pr-only` では「すべての変更系スクリプト」が不正な設定で停止するとする。`07.scripts.md` は、`init.py` も変更系スクリプトに含める。文のとおりに実装すると、設定を直す手段まで止まる。
  - 書き込む前の新しい設定で判定すれば、直せる。試作した配布原本で、`null`・空文字・数値・前後の空白のどれも、両方の統合ポリシーで `init.py --integration-branch main` により直せることを確認した。
  - 計画には、この例外と、直せることを確かめるテストがない。
- **`ticket_status.py`**：`integration_branch` の項目がないと、`Unexpected error: 'integration_branch'` とだけ表示する。`update_changed_files.py` を対象に加えた理由（判断ログ）と同じ問題だが、読み取り専用のため対象から漏れている。
- **`update_changed_files.py --base <ブランチ>`**：比較基点を指定すると、`integration_branch` を使わない。`local-update` で、この場合も停止するのかが書かれていない。

### 推奨する直し方

- `init.py` は、書き込む新しい設定で判定し、不正な設定を直せることを、2.3 節と検証方針に書く。
- `ticket_status.py` も、設定の直し方を案内して停止するようにする。対象外とする場合は、理由を書く。
- `--base` を指定した場合の動作を決める。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 実装する範囲が、計画の文から決まらないため、直す。
  - `init.py` は書き込む新しい設定で判定し、不正な設定を直せるようにする。`--base` を指定した場合の動作も書く。
  - `ticket_status.py` は、起票済みの `20261229-115736-ticket-warn-stale-base-and-started-tickets` で扱う。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の 2.3 節に、`init.py` は書き込む新しい設定で判定することと、`update_changed_files.py --base` の動作を加えた。検証方針の 5・6 にも加えた。`ticket_status.py` は、起票済みのチケットで直すことと理由を、対象外に書いた。
- **確認**：現在の配布原本で、不正な設定 5 通り（項目なし・`null`・空・前後の空白・数値）を、どちらの統合ポリシーでも `init.py --integration-branch main` で直せた。
- **関連コミット**：未コミット（比較基点 `d02ac5b` からの差分）

## 独立再確認結果

- **結果**：解消（2026-12-29）
- **確認した方法**：
  - 2.3 節と検証方針の 5・6 に、`init.py` と `--base` の扱いが入った。`ticket_status.py` は、対象外に理由があり、引き継ぎ先のチケットの 4 番目の項目と AC 4 にも載っている。
  - `init.py --integration-branch main` で、不正な設定 5 通り（項目なし・`null`・空・前後の空白・数値）を、どちらの統合ポリシーでも直せた。
  - `integration_branch` が `null` のとき、`update_changed_files.py --base main` は、`local-update` では成功し、`pr-only` では停止した。計画の説明と合う。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0（比較基点 `d02ac5b` からの未コミットの差分）
- **未確認事項**：Windows での動作。AC 5 と停止する範囲の食い違いは、新しい指摘 `planning-round2-002-stop-scope-conflicts-with-ac5` に分けた。
