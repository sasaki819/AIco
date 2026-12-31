---
id: implementation-round1-002-sync-target-root-remediation-missing
title: doctor.py の _sync_error_remediation に同期先ルート非ディレクトリ異常の分岐がない
status: done
created: 2026-12-31 01:02:03
updated: 2026-12-31 02:03:20
severity: minor
reviewer: worker-high
---

# doctor.py の _sync_error_remediation に同期先ルート非ディレクトリ異常の分岐がない

## 対象

- `template/management/scripts/doctor.py`（L286-304）
- `template/management/scripts/_lib/agents_sync.py`（L882-885）
- 比較基点：`4f9e40a`（作業ツリー上の未コミット差分を対象）

## 指摘内容と根拠

同期先ルート（`.claude/skills` または `.github/skills`）がシンボリックリンクまたは通常ファイルの場合、ツール有効時に `_plan_skills_mirror_from_map()`（`agents_sync.py` L882-885）は次のエラーを `plan.errors` へ追加する。

```text
<dst_rel>: 同期先ルートが通常ディレクトリではありません（シンボリックリンクまたはファイル）
```

しかし、`doctor.py` の `_sync_error_remediation()`（L286-304）には該当する分岐がない。  
そのため、既定のフォールスルー文言 `"aico-manifest.json やテンプレートを確認してください"` が返却され、利用者が原因箇所を正しく直せない。

最小再現（Linux 一時ディレクトリ・`.github/skills` を通常ファイルへ置換後に `doctor.py --all-checks --json` を実行）：

```text
ERROR .github/skills: 同期先ルートが通常ディレクトリではありません（シンボリックリンクまたはファイル） => aico-manifest.json やテンプレートを確認してください
```

推奨修正：

- `_sync_error_remediation()` に `"同期先ルートが通常ディレクトリではありません"` 等の判定分岐を追加し、該当パスのシンボリックリンクまたはファイルを退避・削除して `tools/aico sync_agents` を実行するよう案内すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-31 人間承認）
- **理由**：同期先ルート非ディレクトリ異常時に的確な修復案内を返すことで利用者の自己修復性を高めるため。

## 修正内容

- `template/management/scripts/doctor.py` の `_sync_error_remediation()` に `"同期先ルートが通常ディレクトリではありません"` の判定分岐を追加した。
- 同期先ルート（`.claude/skills` または `.github/skills`）がシンボリックリンクまたは通常ファイルの場合に、該当パスのシンボリックリンクまたはファイルを退避・削除してから `tools/aico sync_agents` を実行する修復案内を返すよう修正した。
- 関連コミット：未コミット（作業ツリー上の修正、`implementation-round1-002` 対応）

## 独立再確認結果

- **判定**：解消（`status: done`、2026-12-31 再確認）
- **確認内容**：
  - `template/management/scripts/doctor.py` の `_sync_error_remediation()`（L301-302）に `"同期先ルートが通常ディレクトリではありません"` の判定分岐が追加され、退避・削除後に `tools/aico sync_agents` を実行する修復案内を返すことを確認した。
  - `template/management/scripts/_lib/agents_sync.py` L884 のエラー文言と一致し、先行分岐との衝突がないことを確認した。
  - `test_doctor_sync_target_root_non_directory_error_and_remediation` の通過により、`.github/skills` 通常ファイルおよび `.claude/skills` シンボリックリンク双方でエラーおよび修復案内が出力されることを確認した。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・実物照合＋最小再現＋関連単体テスト 79 件通過）
- **未確認事項**：全自動テストスイート・Windows 11（管理者／通常権限）実機テスト・Windows ジャンクション（`Path.is_junction`）挙動・`tools/aico doctor --strict`・各 AI ツール実機動作確認は未実施（修正差分は未コミット・`4f9e40a` 基点）
