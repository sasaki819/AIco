---
id: planning-round1-010-windows-verify-and-ac-test-gaps
title: Windows検証手順の具体性とACテスト観点（改行・Cat3/4・不正--mode）が不足
status: done
created: 2026-12-23 20:32:49
updated: 2026-12-24 01:44:12
severity: minor
reviewer: worker-high
---

# Windows検証手順の具体性とACテスト観点（改行・Cat3/4・不正--mode）が不足

## 対象

- [plan.md](../../plan.md) 59 行目・66〜73 行目（ステップ一覧および検証方針）
- 比較基点：`main`（`3f3ee48`）
- 照合先：[index.md](../../index.md) AC 3・AC 5、`template/tools/aico` 20〜22 行目

## 指摘内容と根拠

検証方針に以下の具体性不足および AC 観点の記載漏れがある。

- **Windows 検証手順の具体性不足**：`plan.md` 59 行目・73 行目は `ssh win11` での `python3 -m unittest discover -s tests -v` と `tools\aico.bat doctor --strict` を記載する。Windows 環境では `python3` が WindowsApps スタブである可能性があるため `py -3`（または `uv run python`）の併用と、作業パス（例：`C:\Users\sasaki\data\aico`）・`gsudo -i Medium` 実行例・クリーン復帰確認手順を明記すべきである。
- **本体 `tools/aico doctor --strict` と新版コードの区別**：`plan.md` 51 行目のとおりルート直下の `management/scripts/` は対象外（旧版）である。本体での `tools/aico doctor --strict`・`tools\aico.bat doctor --strict` は既存運営領域の健全性確認であり、新版 `--mode` のラッパー経由動作は `tests/test_daily_scripts.py` の一時リポジトリ経由で検証される旨を明記すると誤認を防げる。
- **AC テスト観点の記載漏れ**：AC 3 が明示する改行コード（CRLF）検査および Category 3（`tools/aico` 改行・属性等）・Category 4（スキル同期ドリフト）、さらに `--mode invalid` の引数エラー（終了コード `2`）およびタグ push / `GITHUB_REF_TYPE` 単独ケースが検証方針に明記されていない。

- **改善提案**：Windows 検証の具体コマンドと旧版／新版の区別、および不足しているテスト観点を検証方針へ追記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：Windows 11 検証手順（`py -3` / `uv run python`・`C:\Users\sasaki\data\aico`・`gsudo -i Medium`・クリーン復帰）、本体旧版スクリプトとテスト一時リポジトリ新版の区別、および不足している AC テスト観点（改行・Cat 3/4・不正 `--mode` 終了コード 2・タグ push 等）を `plan.md` へ追記する。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の「ステップ一覧」および「検証方針」を更新し、Windows 11 検証手順（`C:\Users\sasaki\data\aico`・`py -3` / `uv run python`・`gsudo -i Medium`・クリーン復帰）、本体旧版スクリプトとテスト一時リポジトリ新版の検証区別、および AC テスト観点（CRLF 改行・Category 3/4・`--mode invalid` 終了コード 2・タグ push 等）を追記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：[plan.md](../../plan.md) 120 行目・127 行目・136〜138 行目・143〜144 行目で、Windows 11 検証手順（`C:\Users\sasaki\data\aico`・`py -3` / `uv run python`・`gsudo -i Medium`・`git status` クリーン復帰）、本体旧版スクリプトと一時リポジトリ新版の区別、および AC テスト観点（CRLF 改行・Category 3/4・`--mode invalid` 終了コード `2`・タグ push・`GITHUB_REF_TYPE` 単独）が明記されたことを確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：計画再確認のため実装・自動テスト実行・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
