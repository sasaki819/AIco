---
id: planning-round2-002-stop-scope-conflicts-with-ac5
title: 不正な `integration_branch` で停止する範囲が、AC 5 と合わない
status: done
created: 2026-12-29 14:01:57
updated: 2026-12-29 15:51:57
severity: minor
reviewer: worker-high
---

# 不正な `integration_branch` で停止する範囲が、AC 5 と合わない

## 対象

- `plan.md:43-44`（2.3 節「統合ブランチ名を使う変更系スクリプト」）、`plan.md:181`（検証方針の 5・6）
- `index.md` の AC 5
- `docs/03.spec/07.scripts.md` 2.3 節（ブランチガードの表）
- 比較基点：`d02ac5b (+uncommitted)`

## 指摘内容と根拠

- AC 5 は、「`integration_branch` が未設定または不正な値のとき、変更系スクリプトが `local-update` の detached HEAD でも実行を拒否すること」とする。対象を絞っていない。
- 計画が `local-update` で停止するのは、統合ブランチ名を使うスクリプトだけである。今回の修正で加えた `update_changed_files.py --base` も、「停止しない」と明記している。計画どおりに実装すると、AC 5 を文のとおりには満たせない。
- 現在の配布原本で、`integration_branch` を `null` にし、`local-update` の detached HEAD で実行した。次のスクリプトは、統合ブランチ名を使わず、計画でも停止の対象にならない（終了コードはすべて 0）。
  - `update_frontmatter.py`
  - `create_ticket_note.py`
  - `sync_agents.py`
  - `update_changed_files.py --base main`
  - `rebuild_indexes.py --scope reviews --target <チケットID>`
- 最後の `rebuild_indexes.py --scope reviews --target` は、計画の中でも扱いが決まらない。
  - 2.3 節は「一覧の再生成」を、停止する例に挙げている。
  - `07.scripts.md` 2.3 節は、この指定を統合ブランチの確認から除いている。作業ブランチのレビューで使い、統合ブランチ名は使わないためである。

### 推奨する直し方

- AC 5 を、「統合ブランチ名を使う変更系スクリプトが」のように、2.3 節の範囲に合わせる。AC の変更のため、人間の合意を得る。
- 2.3 節の例外に、`--base` と並べて、`rebuild_indexes.py --scope reviews --target` を加える（`local-update` では停止せず、`pr-only` では停止する）。検証方針の 5・6 にも加える。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 計画どおりに実装しても、AC 5 を文のとおりには満たせないため、直す。
  - AC 5 を、「統合ブランチ名を使う変更系スクリプトが」に絞る（AC の変更も、人間が承認）。`local-update` では、`update_frontmatter.py` などは統合ブランチ名を使わないため、止める必要がない。
  - `rebuild_indexes.py --scope reviews --target` を、停止しない場合に加える。

## 修正内容

- **修正概要**：[index.md](../../index.md) の AC 5 を、「統合ブランチ名を使う変更系スクリプトが」に絞った。[plan.md](../../plan.md) の 2.3 節で、停止しない場合に `rebuild_indexes.py --scope reviews --target` を加え、検証方針の 5・6 も合わせて直した。範囲を絞る理由と、受け入れる影響は、判断ログに書いた。
- **確認**：`rebuild_indexes.py` が、この指定では統合ブランチの確認を行わず、`pr-only` の確認だけを行うことを、配布原本のコードで確かめた。
- **関連コミット**：未コミット（比較基点 `d02ac5b` からの差分）

## 独立再確認結果

- **結果**：解消（2026-12-29）
- **確認した方法**：
  - AC 5・2.3 節・検証方針の 5・6・判断ログが、「統合ブランチ名を使う変更系スクリプト」の範囲で一致していることを照合した。`07.scripts.md` 2.3 節のブランチガードの表とも合う。
  - `integration_branch` を `null`・空・数値にして、停止しないとされた 2 つの指定を実行した。`local-update` では成功し、`pr-only` では停止し、2.3 節の説明と一致した。
  - 項目がない場合は、`pr-only` でも今は停止しない（既定値の `develop` で判定するため）。2.3 節は項目がない場合も不正な設定とし、`pr-only` ではすべて停止するとしているため、計画どおりに直せば解消する。
  - 判断ログの「設定の誤りは、`doctor.py` が `ERROR` で知らせる」も、不正な設定 5 通りと両方の統合ポリシーで確かめた。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0（比較基点 `d02ac5b` からの未コミットの差分）
- **未確認事項**：Windows での動作
