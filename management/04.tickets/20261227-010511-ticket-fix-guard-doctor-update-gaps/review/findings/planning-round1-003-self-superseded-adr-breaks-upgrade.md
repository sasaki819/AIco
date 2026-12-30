---
id: planning-round1-003-self-superseded-adr-breaks-upgrade
title: "`superseded_by` の自己参照は今のスクリプトで書けるため、`ERROR` にすると更新が最後に失敗する"
status: done
created: 2026-12-29 13:12:18
updated: 2026-12-29 14:01:57
severity: major
reviewer: worker-high
---

# `superseded_by` の自己参照は今のスクリプトで書けるため、`ERROR` にすると更新が最後に失敗する

## 対象

- `plan.md`（2.2 節の 3、判断ログの「`superseded_by` の自己参照（3）」と「`followups` の種別（7）」）
- `template/management/scripts/update_frontmatter.py` の `--set` の処理
- `docs/03.spec/02.records-and-templates.md` 2.3 節
- 比較基点：`54cfce6 (+uncommitted)`

## 指摘内容と根拠

- 判断ログは、自己参照を「親子関係と同じく `ERROR` にする」とする。しかし、親子関係とは前提が異なる。
  - `parent`・`children` の自己参照は、`update_frontmatter.py` が拒否するため、手で書いた場合にだけ生じる。
  - `superseded_by` は、`update_frontmatter.py --set superseded_by=<自分のID>` がそのまま受け付ける。存在しない ID も受け付ける。現在の `template/` で、どちらも終了コード 0 になることを確認した。
- 判断ログは、`followups` を `WARN` にする理由を「以前のスクリプトが受け付けた値であり、`ERROR` にすると、`upgrade.py` の最後の診断が失敗するため」とする。同じ理由が `superseded_by` にも当てはまるが、触れていない。
- 計画の変更を試作して、確かめた。`superseded_by` に自分自身を書いた ADR がある模擬リポジトリを、0.5.1 から更新した。

  | 更新先 | 結果 |
  | :--- | :--- |
  | 現在の配布原本 | 成功する |
  | 計画どおり `ERROR` にした配布原本 | ステップ 5 で失敗する。版は新しくなり、6 件の変更が作業ツリーに残る |

- 計画は `doctor.py` だけを直すため、更新した後も、同じスクリプトで不正な記録を新しく作れる。`02.records-and-templates.md` 2.3 節が求める「参照先の実在確認、種別チェック、および自己参照禁止検証」とも合わない。

### 推奨する直し方

- `update_frontmatter.py` で、`superseded_by` の自己参照と、実在しない ADR の指定を拒否する。検証方針の 3 にも加える。
- 記録済みの自己参照は、次のどちらにするかを人間が決め、判断ログに理由を書く。
  - `WARN` にする（`followups` と揃い、更新は失敗しない。AC 3 の変更が必要）。
  - `ERROR` のままとし、更新が最後の診断で失敗することを受け入れる（起きるのは、自己参照を書いた導入先に限られる）。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 書き込み時の検査が、仕様書の「参照先の実在確認」「自己参照禁止検証」と合わないため、直す。
  - `update_frontmatter.py` で、`superseded_by` の自己参照と、存在しない ADR の指定を拒否する。
  - 記録済みの自己参照は、`ERROR` のままとする。意味のない値で、書かれている可能性が低く、存在しない ID はすでに `ERROR` であり、直すコマンドも表示するためである。該当する導入先で、`upgrade.py` が最後の診断で失敗することは受け入れる。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の 2.2 節に、`update_frontmatter.py` が `superseded_by` の自己参照と、存在しない ADR の指定を拒否することを加えた。検証方針の 3 にも加えた。記録済みの自己参照を `ERROR` のままとする理由と、受け入れる影響は、判断ログに書いた。
- **関連コミット**：未コミット（比較基点 `d02ac5b` からの差分）

## 独立再確認結果

- **結果**：解消（2026-12-29）
- **確認した方法**：
  - 2.2 節の 3 と検証方針の 3 に、`update_frontmatter.py` が `superseded_by` の自己参照と、存在しない ADR の指定を拒否することが入った。`ERROR` のままとする理由と、受け入れる影響も、判断ログにある。
  - 現在の配布原本は、どちらの指定も終了コード 0 で受け付けた。計画の変更が必要であることを確かめた。
  - 3 項目すべてに自分自身を書いた記録を、`--set-null superseded_by`・`--set-null parent`・`--remove children=<自分のID>` で直せた。どちらの統合ポリシーでも同じで、「外すコマンドを案内する」という計画は実現できる。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0（比較基点 `d02ac5b` からの未コミットの差分）
- **未確認事項**：`ERROR` にした配布原本での `upgrade.py` の失敗（人間が受け入れた影響のため、再現していない）。
