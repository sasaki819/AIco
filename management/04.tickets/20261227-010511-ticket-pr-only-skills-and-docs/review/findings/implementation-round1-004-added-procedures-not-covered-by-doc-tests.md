---
id: implementation-round1-004-added-procedures-not-covered-by-doc-tests
title: 追加した手順の多くが文書の検査に含まれず、消したり逆の内容にしたりしてもテストが通る
status: done
created: 2026-12-28 01:33:08
updated: 2026-12-28 01:49:46
severity: minor
reviewer: worker-high
---

# 追加した手順の多くが文書の検査に含まれず、消したり逆の内容にしたりしてもテストが通る

## 対象

- `tests/test_user_guide.py` の `TestIntegrationPolicyDocs`
- `tests/test_daily_scripts.py` 4351〜4352 行目（`TestPolicyProcedures` の説明）
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- `TestPolicyProcedures` の説明は、「手順の記述は `test_user_guide.py` の `TestIntegrationPolicyDocs` で検査する」としている。しかし、同じクラスが実行する「起票するブランチ」「区切って閉じる」「中止」の手順は、スキルの記述側では検査されていない。
- リポジトリの写しで、記述を 1 か所ずつ書き換えて `python3 -m unittest tests.test_user_guide` を実行した。次の 8 件は、いずれも全件通過した。
  - `aico-ticket-cancel` の表：未着手で統合済みの場合の `pr-only` を「統合ブランチ」に変える（スクリプトに拒否される操作の案内になる）。
  - `aico-ticket-cancel` の表：同じ行の `local-update` を「作業ブランチ」に変える。
  - `aico-ticket-close`：「`pr-only` ではローカルマージを案内する。」に変える。
  - `aico-ticket-close`：「未達成の AC の扱い」の見出し語を消す。
  - `aico-ticket-close`：「3. 途中で区切って閉じる場合」の見出しを消す。
  - `aico-create-ticket` の表：後続チケットを起票するブランチを「新しい管理用ブランチ」に変える。
  - `aico-ticket-plan`：PR の大きさを確認する文を消す（AC 3）。
  - `template/management/templates/ticket-index.md`：「次に取る行動」を変更前の趣旨に戻す（AC 4）。
- 統合ポリシーの検査は、行や文脈に `local-update` か `pr-only` の語があることだけを確かめる。そのため、`pr-only` と書いたうえで禁止された操作を案内する文は、全体一覧の再生成を除いて検出できない。
- 比較のため書き換えたほかの 4 件（一覧再生成の限定、`closing` での直接完了、着手の前提条件、`record_review_run.py` の必須引数）は、期待どおり失敗した。

### 推奨する直し方

- 次の記述を、`_assert_patterns` などで固定する。
  - `aico-ticket-cancel` の中止するブランチの表と、`aico-create-ticket` の起票するブランチの表（行ごとに両方の列を照合する）
  - `aico-ticket-close` の未達成の AC の扱い、区切って閉じる手順、完了後の修正、`pr-only` ではローカルマージを案内しないこと
  - `aico-ticket-plan` の PR の大きさの確認と、`ticket-index.md` の「次に取る行動」
- 固定しない場合は、`TestPolicyProcedures` の説明を、実際に検査している範囲に合わせる。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-28、人間が承認）
- **理由・方針**：ブランチの表のように、誤るとスクリプトに拒否される記述は、検査で固定する。文言を変えるたびにテストの更新が要るため、文全体ではなく、表の値・順序・要となる語だけを検査する。

## 修正内容

- **`tests/test_user_guide.py`**：`TestIntegrationPolicyDocs` に 3 件の検査を加えた。文全体ではなく、表の値・手順の順序・要となる語を固定した。
  - 中止するブランチの表と、起票するブランチの表（行ごとに全列を照合する。中止の表は、仕様書の表とも照合する）
  - `aico-ticket-close` の前提条件の例外、未達成の AC の扱い、`pr-only` ではローカルマージを案内しないこと、区切って閉じる手順の順序、完了後の修正の手順の順序
  - `aico-ticket-start` の前提条件、`aico-ticket-plan` の大きさの確認と分割、`aico-ticket-cancel` の破棄、`ticket-index.md` の「次に取る行動」
- **`tests/test_daily_scripts.py`**：`TestPolicyProcedures` の説明を、実際に検査している範囲（ブランチの表、順序、主な決まり）に合わせた。
- **確認**：リポジトリの写しで記述を 1 か所ずつ書き換え、指摘の 8 件を含む 26 件がすべて失敗することを確かめた。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - **指摘の 8 件**：写しで 1 か所ずつ書き換えると、すべて `TestIntegrationPolicyDocs` が失敗した。
  - **独自の書き換え**：修正前の文面へ戻すものと逆の内容にするものを、スキルと仕様書の中止の表に対して 17 件試し、16 件を検出した。検出しなかった 1 件は、破棄の一覧の「起票前の内容に戻す」を「そのまま残してよい」に変えた場合である。同じ箇所の「次のものを残さない」と完了条件に反する文であり、要となる語だけを固定する方針の範囲内と判断した。
  - **固定しすぎていないか**：意味を変えない言い換え 6 件は、すべて通過した。
  - **`TestPolicyProcedures` の説明**：書かれている検査範囲（ブランチの表、順序、主な決まり）は、実際の検査と一致する。
  - **全体**：全自動テスト 195 件が通過した。`tools/aico doctor --strict` は `WARN`・`ERROR` とも 0 件だった。
  - **補足（`aico-ticket-close` の前提条件の例外）**：解消を確認した。スキル、`06.skills.md` 2.1 節の表と 3.3 節、`04.branching.md` 3.2 節は一致する。模擬リポジトリでは、`done / closing / done` から `--force` で `closing / working` へ戻し、指摘の記録・修正・再確認を経て、完了の確定し直しと統合まで進んだ。`--force` を付けない更新は拒否された。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4（自動テスト）・3.13.18（uv run） / uv 0.13.8
- **未確認事項**：Windows 11 での動作と、実際の GitHub / GitLab での PR / MR 操作は未確認（ローカルのリモートと squash マージで模擬した）。
