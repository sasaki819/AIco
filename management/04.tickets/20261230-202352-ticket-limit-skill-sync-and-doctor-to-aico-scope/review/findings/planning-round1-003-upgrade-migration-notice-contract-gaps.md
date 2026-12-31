---
id: planning-round1-003-upgrade-migration-notice-contract-gaps
title: upgrade.py の独自スキル移行案内に JSON 契約・symlink 誤検知・通知仕様の漏れがある
status: done
created: 2026-12-30 22:44:49
updated: 2026-12-30 23:23:08
severity: major
reviewer: worker-high
---

# upgrade.py の独自スキル移行案内に JSON 契約・symlink 誤検知・通知仕様の漏れがある

## 対象

<!-- 対象ファイル・行範囲・比較基点を記載する -->

- `management/04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/plan.md`（L19-23）
- `management/04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/notes/001-impact-analysis.md`（L29-37）
- `installer/upgrade.py`（L1549-1557, L1666-1681）
- 比較基点：`4f9e40a`（チケット配下の未コミット `plan.md` および `notes/001-impact-analysis.md` を対象）

## 指摘内容と根拠

<!-- 問題点と仕様・実物に基づく根拠を記載する -->

`installer/upgrade.py` による既存独自スキルコピー移行案内（`cur_t <= (0, 5, 1) < tgt_t`）に、以下の契約・境界ケースの仕様漏れがある。

1. **JSON 出力に `remediations` が含まれない**：  
   `plan.md` L22 は「`warnings` および `remediations` で各自管理への移行案内を出力する」とするが、現行 `installer/upgrade.py`（L1551-1557, L1666-1681）は `warn_remediations` をテキスト出力（L1670）へ展開するだけで、JSON 出力の `data`（`meta`）へ `remediations` を収録しない。  
   `--json` / `--pretty` 利用者やテストへ移行案内を返すため、`data["remediations"]` を追加するか、`warnings` 本文自体へ案内文を含めるかを確定する必要がある。  
   あわせて、`warnings` 非空時は `status: "warn"`・終了コード `0` となる契約も明記すべきである。

2. **シンボリックリンクによる誤検知**：  
   現行 `iter_skill_files()`（`_lib/agents_sync.py` L647-654）はシンボリックリンクを同期対象外としていた。  
   導入先がすでに `.claude/skills/<name>` や `.github/skills/<name>` を `.agents/skills/<name>` へのシンボリックリンクとして各自管理している場合、または同期先ルート（`.claude/skills` / `.github/skills`）や `.agents/skills` 自体がシンボリックリンクの場合、`is_dir()` のみで判定すると誤警告になる。  
   各ディレクトリの判定に `not is_symlink()` を課す条件を明記する必要がある。

3. **ツール無効時の扱い・通知粒度・検出タイミングが未定義**：  
   - 「実在する同期先」が `cur_manifest["tools"]` で有効なツールのみを指すのか、無効化済みでもディレクトリが実在すれば検査するのかが曖昧である。
   - 同名スキルが複数ある場合や、`.claude/skills/` と `.github/skills/` の双方に存在する場合の警告粒度（1 スキル 1 件／同期先ごと 1 件／全体集約 1 件）が未定義である。
   - ステップ 5（`doctor.py`）が失敗して終了コード `1` となった場合、ステップ 4 までに `aico_version` が更新済みとなり次回再実行では移行案内が再表示されない挙動を踏まえ、検出タイミング（事前検証時かステップ 4 前か）を整理しておくことが望ましい。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-30 人間承認）
- **理由**：`upgrade.py` の JSON 契約・シンボリックリンク誤検知防止・ツール無効時や通知粒度の仕様を事前に確定させるため。

## 修正内容

- `plan.md` 第 2 節・ステップ 4 および `notes/001-impact-analysis.md` 第 2 節を更新し、Step 2 開始前（`--dry-run` 含む）での検出タイミング、`cur_manifest["tools"]` 非依存の実在ディレクトリ走査、全ルート・直下エントリの `is_dir() and not is_symlink()` 制約、1 スキル 1 件で案内文を `warnings` 本文へ含める JSON 契約（`status: "warn"`・終了コード `0`）を明記した（作業ツリー上・未コミット）。
- 再確認差し戻しへの追記：`UpgradeError` に `warnings` リストを任意保持できるように拡張し、Step 4・Step 5 失敗時の `except UpgradeError` でも JSON の `warnings` 配列およびテキスト出力へ検出済みの移行案内を必ず出力する設計を `plan.md` 第 2 節および `notes/001-impact-analysis.md` 第 2 節へ明記した（作業ツリー上・未コミット）。

## 独立再確認結果

- **判定**：差し戻し（`status: in-progress` 維持、2026-12-30）
- **解消済みの点**：
  - `cur_manifest["tools"]` の有効／無効にかかわらず実在する `.agents/skills`・`.claude/skills`・`.github/skills` を走査する方針が明記されている。
  - ルートおよび直下エントリの双方へ `is_dir() and not is_symlink()` を課す方針が明記されている。
  - 検出スキルごとに 1 件、`warnings` 本文自体へ移行案内文を含めて出力する契約（成功時は `status: "warn"`・終了コード `0`）および Step 2 開始前（`--dry-run` 含む）の検出タイミングが明記されている。
- **差し戻し理由**：
  - `plan.md` 第 2 節は「Step 5 の `doctor.py` が失敗終了しても案内が表出する」と記載しているが、現行 `installer/upgrade.py` L1551-1556 は `doc_proc.returncode != 0` 時に `raise UpgradeError(...)` で脱出し、`except UpgradeError`（L1684-1692）は `warnings` を出力しない。
  - Step 4 内の `sync_agents.py` / `rebuild_indexes.py` 失敗時（L1493-1494, L1514-1515）も同様に `warnings` が捨てられるうえ、Step 4 で `aico_version` が更新済みとなるため再実行しても `cur_t <= (0, 5, 1) < tgt_t` が成立せず、移行案内が永久に表示されない。
  - `UpgradeError` へ `warnings` を保持させて `except UpgradeError` の `_emit()` およびテキスト出力へ反映する設計変更、または Step 5 等の失敗メッセージへ移行案内を併記する実装方針を `plan.md` 第 2 節・ステップ 4 および `notes/001-impact-analysis.md` へ明記すること。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・静的実物照合）
- **未確認事項**：計画再確認のため実装・自動テスト（Linux / Windows 11）・`tools/aico doctor --strict`・AI ツール実機動作確認は未実施。`plan.md` および `notes/001-impact-analysis.md` はコミット前の作業ツリー差分（`4f9e40a` 基点）。

- **判定（2026-12-30・round2 再確認）**：解消（`status: done` へ更新）
- **確認内容**：
  - `plan.md` 第 2 節（L25）および `notes/001-impact-analysis.md` 第 2 節（L36）に、`UpgradeError` への `warnings` リスト任意保持と、Step 4（`sync_agents.py` / `rebuild_indexes.py`）または Step 5（`doctor.py`）失敗時の `except UpgradeError` で JSON の `warnings` 配列およびテキスト出力へ検出済みの移行案内を必ず出力する設計が明記された。
  - 実物 `installer/upgrade.py` の `UpgradeError`（L68）、`aico_version` 更新後の全失敗箇所（`sync_agents.py` L1494・`rebuild_indexes.py` L1515・`doctor.py` L1556）、および `except UpgradeError`（L1684-1692）と整合することを確認した。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・静的実物照合）
- **未確認事項**：計画再確認のため実装・自動テスト（Linux / Windows 11）・`tools/aico doctor --strict`・AI ツール実機動作確認は未実施であり、`plan.md` および `notes/001-impact-analysis.md` はコミット前の作業ツリー差分（`4f9e40a` 基点）である。
