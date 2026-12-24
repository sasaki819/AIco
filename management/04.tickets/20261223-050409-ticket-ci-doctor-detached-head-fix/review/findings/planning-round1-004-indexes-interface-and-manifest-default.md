---
id: planning-round1-004-indexes-interface-and-manifest-default
title: 判定関数・check_index_freshness()の互換契約とintegration_branch既定値差異が未定義
status: done
created: 2026-12-23 20:32:48
updated: 2026-12-24 01:44:11
severity: major
reviewer: worker-high
---

# 判定関数・check_index_freshness()の互換契約とintegration_branch既定値差異が未定義

## 対象

- [plan.md](../../plan.md) 12 行目・17 行目・39〜42 行目・63〜65 行目
- 比較基点：`main`（`3f3ee48`）
- 照合先：`template/management/scripts/_lib/indexes.py` 334〜336 行目、`template/management/scripts/doctor.py` 293 行目・1037〜1049 行目、`template/management/scripts/_lib/validation.py` 160 行目

## 指摘内容と根拠

既存コード `template/management/scripts/_lib/indexes.py` 334〜336 行目は以下のシグネチャと既定値を持つ。

```python
def check_index_freshness(ctx: AicoContext, *, current_branch: str | None) -> list[str]:
    integration = ctx.manifest.get("integration_branch", "develop")
```

一方、`plan.md` には以下のインターフェース契約および異常時既定値が定義されていない。

- **新設判定関数の契約と環境変数注入**：関数名・引数・戻り値型が未定義である。単体テストで `os.environ` を汚染せず検証するには、`env: Mapping[str, str] | None = None` を注入可能にする必要がある。
- **`check_index_freshness()` の後方互換と二重判定防止**：既存の `check_index_freshness(ctx, current_branch=...)` 呼び出しを壊さない既定値付きキーワード引数（`mode` / `target_branch` 等）にするのか、`doctor.py` 側で 1 回だけ判定した結果を渡して `data.mode` との不一致を防ぐのかが未定義である。
- **優先 4 フォールバック状態の受け渡し**：`plan.md` 12 行目の `data.mode` は `"integration"` / `"pr"` の 2 値のみだが、`plan.md` 42 行目は優先 4（未確定の detached HEAD）のときだけ `remediation` へ `--mode pr` ヒントを追記する要件である。戻り値にフォールバック判定（例：`is_ambiguous_detached` または `source`）を含める契約が必要である。
- **`integration_branch` 欠落・空文字・非文字列時の既定値差異**：Category 2（`doctor.py` 293 行目）は `str(ctx.manifest.get("integration_branch", ""))` と空文字既定であり、エラーになっても Category 7 は続行する。しかし `indexes.py` 336 行目（および `validation.py` 160 行目）は `"develop"` 既定であり、欠落時に `main` リポジトリが `"develop"` と比較されて誤って `pr` 判定されたり、空文字／`None` 時に非統合ブランチ扱いとなったりする恐れがある。

- **改善提案**：判定関数（`env` 引数・戻り値 dataclass 等）と `check_index_freshness()` の互換シグネチャを確定し、`integration_branch` が非文字列または空文字の場合は安全側（`integration` フォールバック、または統合一致なし）として扱う規定を追記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：判定関数のインターフェース契約（`env` 注入・dataclass 戻り値・優先 4 フラグ）、`check_index_freshness()` の後方互換シグネチャと二重判定防止、および `integration_branch` 欠落・空文字・非文字列時の安全側（`integration`）規定を `plan.md` へ明記する。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) に「合意した仕様 2. モジュール契約とインターフェース後方互換」を新設し、`DoctorModeResolution`（`mode`・`target_branch`・`source`・`is_ambiguous_detached`）、`env` 注入可能な `resolve_doctor_mode()`、`check_index_freshness()` の後方互換シグネチャと二重判定防止、および `integration_branch` 欠落・空文字・非文字列時の安全側（`integration`、`"develop"` 暗黙フォールバック廃止）規定を明記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：[plan.md](../../plan.md) 21〜55 行目で、`DoctorModeResolution`（`mode`・`target_branch`・`source`・`is_ambiguous_detached`）、`env` 注入可能な `resolve_doctor_mode()`、`check_index_freshness()` の後方互換キーワード引数（`mode`・`target_branch`）と二重判定防止、および `integration_branch` 非文字列・空文字時の `"develop"` 暗黙フォールバック廃止と安全側 `integration` 判定が定義されたことを確認した。実装時は `doctor.py` から `ctx.manifest.get("integration_branch")` を `str()` 変換せずそのまま渡す点に留意されたい。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：計画再確認のため実装・自動テスト実行・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
