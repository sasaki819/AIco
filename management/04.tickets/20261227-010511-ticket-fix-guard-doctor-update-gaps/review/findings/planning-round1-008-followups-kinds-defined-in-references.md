---
id: planning-round1-008-followups-kinds-defined-in-references
title: "`followups` の種別の共有先に、`_lib/references.py` が入っていない"
status: done
created: 2026-12-29 13:12:19
updated: 2026-12-29 14:01:57
severity: minor
reviewer: worker-high
---

# `followups` の種別の共有先に、`_lib/references.py` が入っていない

## 対象

- `plan.md`（2.2 節の 7「許容する種別は 1 か所で定義し、`update_frontmatter.py`・`doctor.py`・`_lib/validation.py` で共有する」）
- `template/management/scripts/_lib/references.py:37`
- 比較基点：`54cfce6 (+uncommitted)`

## 指摘内容と根拠

- 許容する種別は、`_lib/references.py` にもある。逆参照の定義 `_BACKLINK_EDGES` が、`("runbook_record", "followups", ("discussion", "ticket"), "followup_from")` と直接書いている。
- 値は今も仕様どおりのため、動作の誤りはない。ただし、計画のとおりに 3 か所だけを共有すると、定義が 2 か所に残り、「1 か所で定義」にならない。
- `references.py` は `validation.py` から定数を読み込んでいるため、`validation.py` に定義を置けば、循環 import にならない。
- `07.scripts.md` 5.3 節のカテゴリ 6 には、「既存差異は Part 1 スコープ外とし」という、今回なくなる差異の説明がある。残すと、仕様書の中で矛盾する。

### 推奨する直し方

- 共有先に `_lib/references.py` を加える。
- `07.scripts.md` の更新に、上の説明を消すことを含める。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 定義が 2 か所に残ると、今後の変更で食い違うおそれがあるため、直す。
  - `_lib/references.py` を共有先に加え、`07.scripts.md` にある、なくなる差異の説明も消す。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の 2.2 節の 7 で、`_lib/references.py` を共有先に加えた。4 節に、`07.scripts.md` の診断項目の表から、なくなる差異の説明を消すことを、検証方針の 7 に、定義が 1 か所だけであることを加えた。
- **関連コミット**：未コミット（比較基点 `d02ac5b` からの差分）

## 独立再確認結果

- **結果**：解消（2026-12-29）
- **確認した方法**：
  - 2.2 節の 7 の共有先に `_lib/references.py` が、4 節に `07.scripts.md` の説明を消すことが、検証方針の 7 に、定義が 1 か所だけであることが入った。
  - `references.py` は `validation.py` から定数を読み込み、逆方向の import はない。定義を `validation.py` に置けば、循環 import にならない。
  - `07.scripts.md` には、同じ差異の説明が、診断項目の表のほかに、`update_frontmatter.py` の説明と `followup_from` の説明にもある。4 節の「2 節で変える動作」に含まれるため、計画の漏れとはしないが、設計のときに 3 か所とも直す必要がある。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0（比較基点 `d02ac5b` からの未コミットの差分）
- **未確認事項**：なし
