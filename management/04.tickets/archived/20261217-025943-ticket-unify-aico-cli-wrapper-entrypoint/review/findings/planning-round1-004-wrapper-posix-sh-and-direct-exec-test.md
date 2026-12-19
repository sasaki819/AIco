---
id: planning-round1-004-wrapper-posix-sh-and-direct-exec-test
title: template/tools/aico の POSIX sh 互換性方針と直接実行テストが未定義である
status: done
created: 2026-12-17 23:32:36
updated: 2026-12-18 00:53:25
severity: minor
reviewer: Independent Plan Reviewer (worker-high)
---

# template/tools/aico の POSIX sh 互換性方針と直接実行テストが未定義である

## 対象

- レビュー対象：[plan.md](../../plan.md)（L7-10・L46・L59-61）
- 実物照合先：`template/tools/aico.sh`（L1-30）、`tests/helpers.py`（L125-136）
- 比較基点：`cdc6165`（作業ツリー上の未コミット `plan.md` / `index.md` を含む）

## 指摘内容と根拠

拡張子なし `template/tools/aico` のシェル互換性とテストでの呼び出し方式について、以下の 2 点が `plan.md` で未定義となっている。

1. **POSIX `sh` 互換性の扱い**
   - 現行 `template/tools/aico.sh` は `#!/usr/bin/env bash`（L1）、`set -euo pipefail`（L2）、`${BASH_SOURCE[0]}`（L11）と `bash` 固有構文を使用している。
   - 拡張子なしの `tools/aico`（gradlew / mvnw 方式）へ改名すると、`sh tools/aico` による起動や `bash` 非導入の最小コンテナ（Alpine Linux や `dash` ベースの `/bin/sh` 環境）での実行が想定されるが、現行構文のままでは `set: Illegal option -o pipefail` や `${BASH_SOURCE[0]}` の置換エラーで即失敗する。
   - `template/tools/aico` にはパイプライン処理がなく（`pipefail` 不要）、`exec` で置き換えるため `source` 実行も想定しない（`$0` で十分）ことから、`#!/usr/bin/env sh`（または `#!/bin/sh`）・`set -eu`・`$0` による POSIX `sh` 互換化を行うか、あるいは `bash` 前提を維持するかを計画へ明記すべきである。
2. **`tests/helpers.py` の `run_wrapper` による直接起動（shebang・実行権限）の未検証**
   - `tests/helpers.py` L134-135 は POSIX 上で `["bash", str(wrapper), *args]` として呼び出しており、`[str(wrapper), *args]` による直接実行を行っていない。
   - このため `run_wrapper` 経由のテストだけでは `template/tools/aico` の shebang 行（`#!/usr/bin/env ...`）と `0o755` 実行権限が実環境で機能することを検証できない。  
     POSIX 上では直接起動テスト（`[str(wrapper), ...]`）を少なくとも 1 ケース含める方針を計画へ追記することが望ましい。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：拡張子なし `template/tools/aico` は POSIX `sh`（`#!/usr/bin/env sh`・`set -eu`・`$0`）互換化し、POSIX 環境での直接起動テスト（shebang・`0o755` 検証）を計画へ明記するため。

## 修正内容

- **修正概要**：[plan.md](../../plan.md)（合意した仕様 1・ステップ一覧 Step 1/7・検証方針 1・判断ログ）を更新し、`template/tools/aico` を POSIX `sh` 互換（`#!/usr/bin/env sh`・`set -eu`・`dirname "$0"`、`pipefail`・`BASH_SOURCE[0]` 排除）とする方針と、POSIX 環境で `[str(wrapper), ...]` による直接起動テスト（shebang・`0o755` 実行権限の実動作確認）および `sh <wrapper>` 起動テストを追加する検証観点を明記した。
- **関連コミット**：作業ブランチ上の未コミット変更として反映済み（比較基点 `cdc6165`）

## 独立再確認結果

- **判定**：解消
- **照合根拠**：
  1. POSIX `sh` 互換化方針：[plan.md](../../plan.md) L7・L31・L48・L87 で、`template/tools/aico` を `#!/usr/bin/env sh`・`set -eu`・`dirname "$0"` 構成へ改訂して `pipefail`・`BASH_SOURCE[0]` 等の `bash` 固有構文を排除し、`sh tools/aico` や `dash`／最小コンテナの `/bin/sh` 環境でも動作させる判断および根拠が明記されたことを確認した。
  2. 直接起動および `sh` 起動テスト追加：[plan.md](../../plan.md) L54・L63 で、POSIX 環境では `run_wrapper` 経由に加えて `[str(wrapper), ...]` による直接起動（shebang 行と `0o755` 実行権限の実動作確認）および `sh <wrapper>` による POSIX `sh` 互換起動を少なくとも各 1 ケース検証する方針が明記されたことを確認した。
- **実行環境**：Ubuntu Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：Windows 11（PowerShell・cmd.exe・Git Bash）・PowerShell 7・macOS 実機実行（計画再確認のためコード編集・テスト実行は未実施）
