---
id: planning-round2-001-status-git-fetch-regex-position
title: 項目 21（#21）の git fetch 定型文配置が before_search 正規表現と衝突する
status: done
created: 2027-01-01 22:22:33
updated: 2027-01-01 22:37:45
severity: minor
reviewer: worker-high
---

# 項目 21（#21）の git fetch 定型文配置が before_search 正規表現と衝突する

## 対象

- **対象ファイル**：[plan.md](../../plan.md) §2（`aico-ticket-status`・`aico-review` `#21`）
- **比較基点**：`1eac0d5 (+uncommitted)`

## 指摘内容と根拠

[plan.md](../../plan.md) §2 の `#21`（L44）には、以下の記述がある。

```markdown
対応する作業ブランチがあれば（リモートがある場合は、先に `git fetch` する）`git show <作業ブランチ>:<管理ルート>/04.tickets/<チケットID>/index.md` 等や作業ブランチ上で実態を確認し
```

この括弧書きをそのまま配布原本スキル・仕様書・ガイドへ反映すると、`tests/test_user_guide.py:1400-1425`（`test_integration_branch_is_updated_only_by_commands_that_stop_on_divergence`）が失敗する。

| 根拠箇所 | 確認した事実 |
| :--- | :--- |
| `tests/test_user_guide.py:1405-1407` | `before_search = re.compile(r"(?:^ *- |(?<=。))(?:リモートがある場合は、先に|別の clone から push されたブランチは、) ?`git fetch` する")` と定義されており、許容定型文の直前は箇条書き行頭 `- ` または句点 `。` のみに限定されている |
| `tests/test_user_guide.py:1423-1425` | 文中（直前が `、` 等）の `git fetch` 定型文を意図的に除外しない回帰テストが入っている |
| `management/04.tickets/20261229-115736-ticket-fill-skill-procedure-gaps/plan.md` §2（`#21`） | 「あれば（リモートがある場合は、先に `git fetch` する）」と直前が `（` の文中括弧書きになっている |

**推奨修正**：

- [plan.md](../../plan.md) §2（`#21`）で、「リモートがある場合は、先に `git fetch` する。」を句点 `。` の直後または箇条書き行頭 `- ` の直後へ独立文として配置する方針を明記すること（例：「対応する作業ブランチがあれば、そのブランチの実態を確認する。リモートがある場合は、先に `git fetch` する。`git show ...` や作業ブランチ上で……」）。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-01）
- **理由**：`#21` の `git fetch` 定型文を `tests/test_user_guide.py` の `before_search` 許容位置（行頭 `- ` または句点 `。` 直後）へ整え、実装時の正規表現衝突を回避するため。

## 修正内容

- [plan.md](../../plan.md) §2 `#21` の文中括弧書き「（リモートがある場合は、先に `git fetch` する）」を改め、前置き文「リモートがある場合は、先に `git fetch` する。」を `tests/test_user_guide.py:1405-1407` の `before_search` 制約に合わせて行頭 `- ` または句点 `。` の直後に独立文として配置する方針へ修正した。
- [001-gap-analysis.md](../../notes/001-gap-analysis.md) §3 の `test_integration_branch_is_updated_only_by_commands_that_stop_on_divergence` 行にも行頭 `- ` または句点 `。` 直後配置の要件（`L1405-1407`）を追記した。
- 関連コミット：作業ブランチ未コミット（再確認後にコミット予定）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **確認結果**：[plan.md](../../plan.md) §2（`#21`）および [001-gap-analysis.md](../../notes/001-gap-analysis.md) §3（`test_integration_branch_is_updated_only_by_commands_that_stop_on_divergence` 行）を実物照合し、解消を確認した。
  - `plan.md` §2（`#21`）の文中括弧書きが削除され、前置き文「リモートがある場合は、先に `git fetch` する。」を行頭 `- ` または句点 `。` の直後に独立文として配置する方針へ改められていることを確認した。
  - `tests/test_user_guide.py` の `L1405-1407`（`before_search` 正規表現）が `(?:^ *- |(?<=。))(?:リモートがある場合は、先に|別の clone から push されたブランチは、) ?`git fetch` する` であり、行頭 `- ` または句点 `。` 直後の配置で正しく除外されることを確認した。
  - `001-gap-analysis.md` §3 の当該行にも同様の配置要件と `L1405-1407` 参照が追記されていることを確認した。
- **実行環境**：Linux / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）は未確認、模擬リポジトリおよび自動テスト実行（planning 成果物の静的事前照合のため対象外）
