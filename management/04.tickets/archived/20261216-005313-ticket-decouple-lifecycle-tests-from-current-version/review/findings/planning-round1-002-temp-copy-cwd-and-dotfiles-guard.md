---
id: planning-round1-002-temp-copy-cwd-and-dotfiles-guard
title: 仮想将来版（9.9.9）一時コピー検証におけるカレントディレクトリとドットファイル複製条件の明記不足
status: done
created: 2026-12-16 09:49:08
updated: 2026-12-16 12:54:33
severity: minor
reviewer: Independent Plan Reviewer (worker-high)
---

# 仮想将来版（9.9.9）一時コピー検証におけるカレントディレクトリとドットファイル複製条件の明記不足

## 対象

- `management/04.tickets/20261216-005313-ticket-decouple-lifecycle-tests-from-current-version/plan.md`（19・25 行目）
- 照合先：`tests/helpers.py`（16 行目）、`tests/test_user_guide.py`（10–14・152・368–376 行目）
- 比較基点：`main`（`047fdc6`）

## 指摘内容と根拠

- **問題点**：`/tmp` 配下への一時コピーで仮想将来版（`9.9.9`）回帰検証を行う際の「ドットファイルを含むリポジトリ全体複製」および「複製先ディレクトリへ `cd` した状態でのテスト実行」という必須前提条件が `plan.md` に明記されていない。
- **実物に基づく根拠**：
  - `tests/helpers.py` 16 行目は `REPO_ROOT = Path(__file__).resolve().parent.parent` で配布元ルートを決定する。元リポジトリを作業ディレクトリにしたまま `uv run -m unittest discover -s /tmp/<copy>/tests` のように実行すると、カレントディレクトリの `tests` パッケージが優先インポートされて `REPO_ROOT` が元リポジトリ（`0.3.0`）を指し、偽通過する恐れがある。
  - `tests/test_user_guide.py` 152 行目（`test_repo_gitattributes_enforces_lf_and_bat_crlf`）は `REPO_ROOT / ".gitattributes"` を検査するため、`cp -r *` のようにドットファイルを取りこぼす複製方法では検証が失敗する。
- **修正案**：`plan.md` 25 行目に「`.gitattributes` 等の隠しファイルを含めて複製すること（`cp -a` / `shutil.copytree` 等）」および「複製先ルートへ `cd` した状態で `uv run -m unittest discover -s tests -v` を実行すること」を追記する。

## 採否判断（人間選別）

- 採用（`in-progress`）：2026-12-16 人間判断により採用。一時コピー上の `9.9.9` 回帰検証で偽通過・ドットファイル漏れを防ぐため、複製条件と `cd` 実行条件を `plan.md` へ明記する。

## 修正内容

- `plan.md` のステップ 3 および `## 検証方針`（仮想将来版回帰検証）を更新し、`.gitattributes` 等のドットファイルを含むリポジトリ全体の複製および複製先ルートディレクトリへ `cd` した状態での `unittest` 実行を必須前提として追記した（作業ブランチ上の未コミット変更として反映済み）。

## 独立再確認結果

- **判定**：解消（2026-12-16、`Independent Plan Recheck Reviewer (worker-high)` による実物照合）
- **照合根拠**：`plan.md` 19 行目および 25 行目に、`.gitattributes` 等のドットファイルを含む全体複製（`cp -a` / `shutil.copytree` 等）と複製先ルートへ `cd` した状態での `uv run -m unittest discover -s tests -v` 実行が明記されていることを確認。
- **実行環境**：Linux `7.0.0-48-generic` / `Python 3.14.4` / `uv 0.13.8`（`uv run` 実行系 `Python 3.13.18`） / `git 2.53.0` / `doctor --strict`（`OK=9 / WARN=0 / ERROR=0`）
- **未確認事項**：`/tmp` 一時コピー上での `9.9.9` 実テスト実行（実装フェーズで実施予定）、Windows 11 実機検証（`v0.4.0` リリース手順 4 へ委譲）
