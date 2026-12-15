---
id: design-round1-001-install-init-pretty-branch-and-test
title: installer/install.py の --init と --pretty 単独指定時の分岐・出力連携が計画・仕様から抜け落ちている
status: done
created: 2026-12-14 21:42:43
updated: 2026-12-14 23:14:22
severity: major
reviewer: worker-high
---

# installer/install.py の --init と --pretty 単独指定時の分岐・出力連携が計画・仕様から抜け落ちている

## 対象

* 比較基点：`0af0e18`（`main`）〜作業ツリー
* `management/04.tickets/20261211-080653-ticket-compact-script-json-and-dedup-output/plan.md`（L14・L63・L80）
* `docs/03.spec/08.adoption-and-migration.md`（L107-109・L262）
* 参照実装：`installer/install.py`（L776・L785-839・L848・L858・L866）

## 指摘内容と根拠

* `docs/03.spec/08.adoption-and-migration.md` L109 は、`install.py` の `--pretty` について「`--json` 未指定の単独指定時も JSON 出力を有効化」と定めている。
* 一方、`plan.md` L12-13 では `init.py` の対話判定および `update.py` の `_delegate()` 転送を明示しているものの、`install.py` については L14・L63 で「`_emit()` のコンパクト化＋`--pretty` 対応」のみを記載しており、`--init` 併用時の分岐が抜け落ちている。
* 現行 `installer/install.py` L789 は `if args.as_json:` のみで判定し、L818 は `_emit(as_json=True, ...)` を `pretty` 引数なしで呼び出している。このまま改修すると、`install.py --init --pretty`（`--json` なし）実行時に非 JSON 側の分岐（L829-839）へ進み、標準出力へのテキスト出力後に TTY 環境で対話ウィザード待ちとなる（また L818 へ `pretty=args.pretty` を渡さなければ 1 行コンパクト JSON になる）。
* **推奨修正案**：`plan.md` L14・L63 に `install.py` の `if args.run_init:` 分岐（L789）の `args.as_json or args.pretty` 化および全 `_emit(...)` 呼出箇所への `pretty=args.pretty` 引渡しを明記し、`08.adoption-and-migration.md` L262 と `plan.md` L80 に `--init --pretty` 単独指定時の非対話統合整形 JSON テスト観点を追加すること。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-14）
* **理由**：`install.py --init --pretty` 単独指定時の分岐漏れによる対話待ち・非整形バグを設計段階で防ぐため。

## 修正内容

* `management/04.tickets/20261211-080653-ticket-compact-script-json-and-dedup-output/plan.md`（1 節・ステップ 5・検証方針 `tests/test_lifecycle.py`）および `docs/03.spec/08.adoption-and-migration.md`（2.1 節 `--pretty` 行・5.4 節 `installer/install.py` 必須検証ケース）を更新した（関連コミット：未コミット作業ツリー）。
  * `installer/install.py` の `if args.run_init:` 分岐を `if args.as_json or args.pretty:` へ変更して内部で `init.py --json` を実行し、全 `_emit()` 呼出箇所へ `pretty=args.pretty` を渡して非対話で整形 JSON を統合出力する旨およびその検証観点を明記した。
* 検証結果：`python3 -m unittest tests/test_user_guide.py -v`（9/9 OK）、更新文書の `check_utf8_lf` エラー 0 件・`check_markdown_structure` 警告 0 件・禁止語なし。

## 独立再確認結果

* **判定**：解消（`done`、独立ワーカー `worker-high` による実物照合・2026-12-14）
* **確認根拠**：`plan.md`（L14・L63・L80）および `docs/03.spec/08.adoption-and-migration.md`（L109・L262）に `installer/install.py` の `--init` 分岐（`args.as_json or args.pretty`）・全 `_emit()` への `pretty=args.pretty` 引渡しおよび `--init --pretty` 単独指定テスト観点が追記され、参照実装 `installer/install.py`（L776-872）と整合していることを確認。新規指摘なし。
* **実行環境・未確認事項**：Linux / Python 3.14.4（`tests/test_user_guide.py` 9/9 OK、Markdown 品質検査エラー/警告 0 件）。`design` フェーズのため実装反映後の自動テスト（Linux / Windows 11 VM）は次工程 `implementation` で実施予定。
