---
id: 20261204-130001-discussion-release-via-runbook
title: 新バージョンリリース対応の Runbook 化検討
status: done
created: 2026-12-04 13:00:01
updated: 2026-12-04 20:39:14
tickets: []
adrs:
  - 20261204-203914-adr-release-via-runbook
---

# 新バージョンリリース対応の Runbook 化検討

## 概要

AIco 本体の新バージョンリリース対応について、従来のチケット運用から Runbook 運用へ移行すべきかを検討した。
全 4 論点について合意が成立し、定型のリリース工程は統合ブランチ上の Runbook へ一本化し、マイグレーション実装やコード・テスト改修は別チケットへ分離する方針で確定した。

## 背景

`v0.2.0` ではリリース専用のチケットを起票し、`v0.2.1` および `v0.2.2` では直前の機能・不具合修正チケットのスコープにリリース対応を含めて実施した。
現在 `v0.2.2` 以降の変更が複数 `main` へ統合されており、次期バージョンをリリースするにあたり、繰り返し発生する定常作業として Runbook で扱う方が適切かを検討した。

## 確認した事実と仮説

### 確認した事実

* **過去のリリース実施実績**：`v0.2.0` は専用チケットで実施し、`v0.2.1`・`v0.2.2` は直前チケットのスコープへ組み込んで実施した。
* **リリース仕様上のブランチ前提**：[08.adoption-and-migration.md](../../docs/03.spec/08.adoption-and-migration.md) の 4.2 節では、段階 2（リリース準備コミット）・段階 3（自己適用と検証）・段階 4（タグ発行と `latest` 更新）のいずれも統合ブランチ（`main`）上で実施する手順として定義されている。
* **`update` の事前ガード**：`tools/aico.sh update --source .` は、統合ブランチ上かつ作業ツリーがクリーンな状態でなければ実行できない。
* **チケット運用のねじれ**：`v0.2.0` 専用チケットでは作業ブランチ上で段階 2 を行い `main` へマージ後に段階 3〜4 を行う 2 段構えとなり、作業ブランチ責務と `main` 作業が混在した。
* **Runbook 側の対応状況**：`aico-runbook-run` は統合ブランチ上での実施を前提とし、`aico-review` による独立レビューおよび `followups` による別チケット引き継ぎに対応している。
* **先行 Runbook の存在**：[review-worker-models](../05.runbooks/review-worker-models/runbook.md) が、`main` 上で `docs/`・`template/` を更新しつつコード改修は別チケットへ切り出す運用例として稼働している。
* **ブランチ責務とマイグレーション契約**：[04.branching.md](../../docs/03.spec/04.branching.md) の 2 節では統合ブランチ上での実装途中コード更新を禁止しており、[installer/migrations/README.md](../../installer/migrations/README.md) は `check`/`plan`/`apply`/`verify` の契約および冪等性・連鎖テストを要求している。

### 仮説と検討結果

* **Runbook 化の適合性**：リリース手順の定型工程（バージョン定数更新、`CHANGELOG.md` 作成、自己適用、`doctor --strict`、Linux / Windows 11 テスト、タグ発行、`latest` 更新）は Runbook 化により再現性を高められる。
* **コード改修の分離必要性**：マイグレーション実装やコード・テスト改修を Runbook 内で完結させると、`main` 上への途中コミット混入、設計・計画の受け皿不足、変更ファイル自動集計の欠如、および破壊的変更の対応先送りといった懸念が生じるため、別チケットへ分離する構成が安全である。

## 議論・合意事項と理由

* **論点 1（適用範囲）：PATCH を含むすべてのリリースを Runbook へ一本化する**
  * 理由：単発パッチでも機能チケットの責務と分離でき、複数チケットのまとめ出しと同一手順で扱えるためである。
* **論点 2（コード改修・マイグレーションとの境界）：Runbook の範囲を定型更新・検証・公開までとし、マイグレーション実装やコード・テスト改修は事前チケットまたは `followups` チケットへ分離する**
  * 対象範囲：バージョン定数 3 箇所（`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py`）・`CHANGELOG.md`・`installer/migrations/README.md` の更新、自己適用、各種検証、タグ発行、`latest` 更新、および公開確認を Runbook の範囲とする。
  * 理由：[04.branching.md](../../docs/03.spec/04.branching.md) の統合ブランチ責務を守り、非定型の実装・設計・変更ファイル追跡をチケット側で確実に管理するためである。
* **論点 3（タグ打刻とクローズ順序）：自己適用コミットへ `vX.Y.Z` タグと `latest` を打ち、公開確認後に実施記録を `done` にして `rebuild_indexes.py` をコミットする**
  * 理由：`v0.2.0`〜`v0.2.2` の実績と整合し、リリースタグ時点の配布物へ管理記録コミットを混入させないためである。
* **論点 4（独立レビュー要否）：MINOR / MAJOR（および移行判断を伴う場合）は `aico-review` 必須、PATCH は人間確認または任意とする**
  * 理由：変更規模と移行リスクに応じてレビュー負荷を最適化するためである。

## 未決事項

* なし（合意内容を踏まえ、`aico-create-runbook` でリリース用 Runbook を作成する）。

## 関連

* [AIco 本体の新バージョンリリース運用を Runbook へ統一する（ADR）](../03.adr/20261204-203914-adr-release-via-runbook.md)
* [導入・移行・リリース仕様（4.2 節）](../../docs/03.spec/08.adoption-and-migration.md)
* [プロセス定義ポリシー](../../docs/02.policy/04.process-definition.md)
* [ブランチ運用仕様](../../docs/03.spec/04.branching.md)
* [マイグレーション定義](../../installer/migrations/README.md)
* [v0.2.0 リリースチケット](../04.tickets/archived/20261127-124457-ticket-release-v0-2-0-and-latest-branch/index.md)
* [worker_models おすすめ設定見直し手順](../05.runbooks/review-worker-models/runbook.md)
