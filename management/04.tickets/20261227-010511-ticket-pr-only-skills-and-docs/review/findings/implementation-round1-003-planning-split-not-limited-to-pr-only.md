---
id: implementation-round1-003-planning-split-not-limited-to-pr-only
title: "`aico-ticket-plan` の分割の手順が `pr-only` に限定されておらず、`local-update` で進めるとリンクが切れる"
status: done
created: 2026-12-28 01:33:08
updated: 2026-12-28 01:49:46
severity: minor
reviewer: worker-high
---

# `aico-ticket-plan` の分割の手順が `pr-only` に限定されておらず、`local-update` で進めるとリンクが切れる

## 対象

- `template/.agents/skills/aico-ticket-plan/SKILL.md` 29〜30 行目（手順 3 の追加した 2 項目）
- 照合先：`docs/03.spec/06.skills.md` 3.3 節 `aico-ticket-plan` 手順 2（343 行目）、`plan.md` 4.1 節、`index.md` の AC 6
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- 仕様書は、大きさの確認から分割・DoD への記録までを、すべて `pr-only` の場合としている。`plan.md` 4 節も、`aico-ticket-plan` の追加を `pr-only` の場合だけとしている。
- スキルでは 2 つの項目に分かれ、`pr-only` と書かれているのは 1 つ目だけである。2 つ目の「分割に合意した分は AC から外し、`aico-create-ticket` で後続チケットに分ける」は、`local-update` の計画で範囲を分ける場合にも当てはまるように読める。
- `local-update` で必要な操作（コミットしてから統合ブランチへ切り替えることと、起票後に統合ブランチを取り込むこと）は、この項目に書かれていない。模擬リポジトリで、`local-update` のまま 2 つ目の項目だけを実行すると、次のようになった。
  - 作業ブランチ上では、`create_ticket.py` が「統合ブランチ 'main' 上で実行する必要があります」で終了した。
  - コミットせずに `main` へ切り替えると、作業中のチケットの変更が `main` の作業ツリーへ持ち越された。
  - 起票後に作業ブランチへ戻り、DoD に後続チケットへのリンクを書くと、`doctor.py` が「リンク先が存在しません」の `ERROR` を出した。

### 推奨する直し方

- 2 つ目の項目を 1 つ目の子項目にするか、「`pr-only` で」と明記して、仕様書と揃える。
- `local-update` でも使えるようにする場合は、`aico-ticket-close` の「3. 途中で区切って閉じる場合」の手順 2 に従うと書き、AC 6 の例外に含めるかを人間に確認する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-28、人間が承認）
- **理由・方針**：仕様書と計画のとおり、`pr-only` の場合だけの手順とする。`local-update` でも使えるように手順を足す案は、AC 6 の例外を広げることになるため採らない。

## 修正内容

- **`template/.agents/skills/aico-ticket-plan/SKILL.md`**：分割に合意した後の手順を、`pr-only` の項目の子項目にした。仕様書は `pr-only` の場合だけの手順としているため、変更していない。
- **テスト**：`TestIntegrationPolicyDocs` に、大きさの確認と分割の手順が `pr-only` の文脈にあることの検査を加えた。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - **記述**：分割に合意した後の手順は `pr-only` の項目の子項目になり、`06.skills.md` 3.3 節と `plan.md` 4.1 節に一致する。比較基点からの追加はこの項目だけで、`local-update` の手順は変わっていない。
  - **模擬リポジトリ（`pr-only`）**：計画中に同じ作業ブランチで後続チケットを起票し、AC を外して DoD にリンクを記録した。`doctor.py` の `ERROR` は 0 件で、完了と統合まで進んだ。
  - **模擬リポジトリ（`local-update`）**：分割の手順を通らずに、計画から完了・一覧再生成まで進み、`ERROR` は 0 件だった。
  - **テスト**：写しで字下げを元に戻す、`pr-only` を `local-update` に変える、のどちらでも `TestIntegrationPolicyDocs` が失敗した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4（自動テスト）・3.13.18（uv run） / uv 0.13.8
- **未確認事項**：Windows 11 での動作と、実際の GitHub / GitLab での PR / MR 操作は未確認（ローカルのリモートと squash マージで模擬した）。
