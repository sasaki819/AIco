---
id: implementation-round1-002-init-switch-interrupted-ref-sync-not-resumed
title: pr-only から local-update への切替が途中で失敗すると再実行しても双方向参照が補完されない
status: done
created: 2026-12-26 12:53:27
updated: 2026-12-27 00:07:59
severity: minor
reviewer: worker-high
---

# pr-only から local-update への切替が途中で失敗すると再実行しても双方向参照が補完されない

## 対象

- `template/management/scripts/init.py`（L389 補完条件、L395 `save_manifest()`、L410〜L411 参照補完、L448 診断エラーの表示）
- 対比：`docs/03.spec/08.adoption-and-migration.md`（L159 実行手順 7「書込一式」）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **問題**：参照補完の実行条件は「旧ポリシーが `pr-only`」（L389）だが、書き込みは `save_manifest()` が最初で、参照補完はその後である。  
  保存後から補完完了までの間に失敗すると、マニフェストだけが `local-update` になる。同じコマンドを再実行しても旧ポリシーが `local-update` と判定され、補完は実行されない。
- **再現した事実**（模擬リポジトリ、Linux）：
  1. `pr-only` で議事録と、それを `--discussion` で参照するチケットを作成する。
  2. `management/02.discussions/` を書き込み不可にして `init.py --integration-policy local-update` を実行すると、書き込みエラー（終了コード `1`）となる。この時点で変更済みなのは `aico-manifest.json` だけである。
  3. 権限を戻して同じコマンドを再実行しても `synced_ref_files` は `[]` のままで、`doctor` の双方向不一致 `ERROR` により終了コード `1` となる。
  4. `init.py --sync-refs` を実行すると補完され、正常終了する。
- **復旧方法が画面に出ない**：手順 3 の `init.py` の出力は `doctor` のエラー本文だけを並べ、`--sync-refs` の案内（`remediations`）を含まない。利用者は `doctor.py` を別途実行するまで復旧方法を知ることができない。  
  不正値から `local-update` へ修復した場合（自動補完しない仕様）も、片方向参照が残っていれば同じ表示になる。
- **影響範囲**：事前検証を通過した後の入出力エラーや中断に限られる。記録は失われず `--sync-refs` で復旧できるため、重要度は `minor` とした。  
  現在の処理順は承認済み仕様（L159）どおりであり、実装だけの誤りではない。
- **改善案**：参照補完を `save_manifest()` の前へ移し、仕様書の手順 7 も合わせて修正する。  
  複製した実装で順序を入れ替えたところ、同じ失敗の後の再実行で補完まで完了し、`tests/test_lifecycle.py` のテストも全件成功した。  
  順序を変えない場合は、診断エラーの表示に `doctor` の修復案内を含める。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-26）
- **理由**：切替が途中で失敗しても同じコマンドの再実行で復旧できるようにするため、参照の補完を `save_manifest()` より先に行う。  
  承認済み仕様書 `docs/03.spec/08.adoption-and-migration.md` 2.2 節の手順 7 の処理順も変更する（人間が承認）。あわせて、診断エラー時に修復案内を表示する。

## 修正内容

- **修正概要**：`init.py` の書込順を「参照補完 → `save_manifest()` → `pr_template` 配置 → `apply_sync()` → `rebuild_indexes()`」へ変更した。  
  補完や設定の保存が途中で失敗しても、旧ポリシー `pr-only` がマニフェストに残るため、同じコマンドの再実行で補完から再開する。
- **修復案内**：診断エラー時は、各エラー（JSON の `errors` を含む）に `doctor.py` の修復案内を `<エラー> -> <修復案内>` の形で併記する。
- **仕様書**：`docs/03.spec/08.adoption-and-migration.md` 2.2 節の手順 7・8 と 5.4 節の検証項目、`plan.md` §5 の実行順序を合わせて修正した。
- **補足**：手順 5 の事前検証は、順序の変更により補完自身の検証と重複する。動作に影響はなく、承認済みの 8 段階の構成を保つため残した。
- **テスト**：`tests/test_lifecycle.py` に `test_init_interrupted_switch_back_resumes_on_rerun` を追加した。  
  参照補完の途中・設定の保存・同期・一覧再生成の 4 か所で失敗させ、同じコマンドの再実行で切替が完了することを確かめる。修復案内の表示は、既存の 2 テスト（対話・非対話の不正値修復）で確かめる。
- **検証**：Linux（Python 3.14.4）と Windows 11（管理者権限・通常権限、Python 3.15.2）で自動テスト 157 件が失敗 0 件、`doctor --strict` も通過した。  
  Windows 11 通常権限のみ、シンボリックリンク作成権限の不足で既存テストに skip が 24 件ある。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-pr-only-workflow-mode` 上、比較基点 `4729985` からの差分）

## 独立再確認結果

- **判定**：解消（`done`）
- **照合内容**：
  - **再現手順**：模擬リポジトリで `management/02.discussions/` を書き込み不可にして切替を実行した。  
    終了コード `1`、変更ファイルなし、マニフェストは `pr-only` のままだった。  
    権限を戻して同じコマンドを再実行すると補完まで完了し、`doctor.py` は `ERROR` 0 件だった。
  - **部分補完**：親子・ADR・議事録・アーカイブ済み議事録を含む補完対象 6 件について、1〜6 件目の各書き込みで失敗させた。  
    すべての場合で `pr-only` が残り、`doctor.py`（`--mode auto` / `pr` / `integration`）は `ERROR` 0 件だった。  
    再実行後の記録と一覧は、日時と ID を除いて一致した。
  - **修復案内**：不正値から `local-update` へ修復して片方向参照が残る場合、テキスト出力と JSON の `errors` の両方に `tools/aico init --sync-refs` の案内が併記された。  
    案内どおりに実行すると正常終了した。
  - **通常操作への影響**：書込順と修復案内を修正前へ戻した `init.py` と比較した。  
    設定変更・`--sync-refs`・`pr-only` への切替と維持・`local-update` への切替・不正値の修復の 10 ケースを、通常実行と `--dry-run` で確かめた。  
    終了コード・JSON 出力（修復案内を除く）・結果ツリー（日時を除く）はすべて一致した。
  - **記述の一致**：`docs/03.spec/08.adoption-and-migration.md` 2.2 節の手順 7・8 と 5.4 節、`plan.md` §5 と判断ログは、実装・テストと一致する。
  - **テストの検出力**：複製で書込順を戻すと `test_init_interrupted_switch_back_resumes_on_rerun` が失敗した。  
    修復案内の併記を外すと `test_init_invalid_and_missing_policy_without_prompt` と `test_init_wizard_switches_keeps_and_repairs_policy` が失敗した。
  - **自動テスト**：Python 3.14.4・3.11.18 の両方で 157 件が失敗 0 件、skip 0 件だった。
- **実行環境**：Ubuntu 26.04.1 LTS（Linux 7.0.0-48-generic x86_64） / Python 3.14.4・3.11.18 / uv 0.13.8
- **未確認事項**：Windows 11 での実行は再確認していない。  
  例外によらない中断（プロセスの強制終了など）は再現していない。
