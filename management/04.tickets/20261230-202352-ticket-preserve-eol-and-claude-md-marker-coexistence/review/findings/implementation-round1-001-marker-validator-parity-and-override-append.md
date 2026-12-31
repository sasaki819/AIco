---
id: implementation-round1-001-marker-validator-parity-and-override-append
title: install.py・upgrade.py の _validate_html_markers() と validate_markers() の検証不一致および自己破損
status: done
created: 2026-12-31 22:26:38
updated: 2027-01-01 01:59:34
severity: major
reviewer: worker-high
---

# install.py・upgrade.py の _validate_html_markers() と validate_markers() の検証不一致および自己破損

## 対象

- 比較基点：`main`（`6151667`）
- [plan.md](../../plan.md) §3（`install.py`・`upgrade.py` 事前検証）
- `installer/install.py`（L547-640, L606-615, L840）
- `installer/upgrade.py`（L669, L930-1023, L989-998, L1026-1055, L1502, L1514）
- `template/management/scripts/_lib/markers.py`（L75-207, L149, L197-205）
- `template/management/scripts/_lib/agents_sync.py`（L1178, L1197）
- `template/management/scripts/doctor.py`（L967-968, L980）
- `tests/test_lib.py`（L478-499）

## 指摘内容と根拠

事前検証（`installer/install.py`・`installer/upgrade.py` の `_validate_html_markers()`）と実行時検証（`_lib/markers.py` の `validate_markers()`）に検証ルールの不一致があり、`upgrade.py` の途中更新失敗・導入後エラー・`sync_agents.py` による自己破損を生じる。

| 論点 | 現状と根拠（Python 実測確認済み） | 推奨修正 |
| :--- | :--- | :--- |
| **`AICO:AUTO` `<id>` 書式検査の欠落** | ・`_lib/markers.py:149` は `is_valid_slug(label)`（`^[a-z0-9]+(?:-[a-z0-9]+)*$`）で不正 `<id>` を `ERROR` とする<br>・`installer/install.py:606`・`installer/upgrade.py:989` の `_validate_html_markers()` には同検査がない<br>・`<!-- AICO:AUTO:BEGIN:Bad_Id -->` / `END:Bad_Id` に対し、`validate_markers()` は `ERROR` だが `install.py`・`upgrade.py` は `[]` で通過する（`upgrade.py:1033` の `_strip_override_block_for_upgrade()` 経由の `SKILL.md` も通過する）<br>・結果、`upgrade.py` は Step 2 書込後に Step 4 の `sync_agents.py` で失敗し途中更新状態が残る | `install.py`・`upgrade.py` へ `SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")` を追加し、`_validate_html_markers()` で `<id>` 書式を検査する |
| **`AICO:OVERRIDE:END` 以降テキスト規則の不一致と自己破損** | ・`plan.md` §3 に沿い `_validate_html_markers()` から同規則を切り離したが、`agents_sync.py:1178`・`doctor.py:967-968, 980` は同規則を含む `validate_markers()` をそのまま使用している<br>・`<!-- AICO:OVERRIDE:BEGIN -->\nfoo\n<!-- AICO:OVERRIDE:END -->\nbar\n` を含む `CLAUDE.md` は `install.py`・`upgrade.py` を通過するが、`sync_agents.py`・`doctor.py`（Category 5）で `ERROR` となる（`upgrade.py` では Step 2 書込後の Step 4 で停止する）<br>・さらに `# Custom\n<!-- AICO:OVERRIDE:BEGIN -->\nfoo\n<!-- AICO:OVERRIDE:END -->\n` のように `validate_markers()` を通過する `CLAUDE.md` に対し、`sync_agents.py`（L1197）が末尾へ `<!-- AICO:BEGIN -->` ブロックを追記すると、追記後のファイル自身が `AICO:OVERRIDE:END の後ろに空行以外のテキストが存在します` の `ERROR` となり次回以降の `sync_agents.py`・`doctor.py` が停止する | ・**案A（推奨）**：`AGENTS.md`・`CLAUDE.md` でも `validate_markers()` と一致させ、`_validate_html_markers(..., check_override_trailing=True)` 等で事前停止させつつ、`CLAUDE.md` に `override` ブロックがある場合は末尾追記による自己破損を防ぐ<br>・**案B**：同規則を `SKILL.md` 限定とするなら `_lib/markers.py` 側へ `check_override_trailing: bool = True` を追加し、`agents_sync.py`・`doctor.py` の `CLAUDE.md` / `AGENTS.md` 側と `install.py`・`upgrade.py` を揃える |
| **一致検証テストの抜け漏れ** | ・`tests/test_lib.py:478-499`（`html_marker_samples`）に不正 `<id>` の `AICO:AUTO` および `AICO:OVERRIDE:END` 後テキストが含まれないため、上記不一致が検知されていない | `html_marker_samples` へ上記 2 ケースと `SKILL.md`／`CLAUDE.md` での事前停止・往復テストを追加する |

再現結果（Python 実行）を以下に示す。

```text
[auto_bad_slug] lib=["L1: AICO:AUTO マーカーの <id> 書式が不正です: 'Bad_Id'"] | inst=[] | upg=[]
[override_trailing] lib=['L4: AICO:OVERRIDE:END の後ろに空行以外のテキストが存在します'] | inst=[] | upg=[]
ov validate before: []
ov validate after append: ['L6: AICO:OVERRIDE:END の後ろに空行以外のテキストが存在します']
```

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-01）
- **理由**：`install.py`・`upgrade.py` の事前検証と `_lib/markers.py` の実行時検証の不一致（`AICO:AUTO` `<id>` slug 検証および `AICO:OVERRIDE:END` 以降テキスト規則）を解消し、途中更新失敗および `sync_agents.py` 末尾追記時の自己破損を防止するため。

## 修正内容

- `installer/install.py` および `installer/upgrade.py` に `SLUG_RE` を追加し、`_validate_html_markers()` へ `AICO:AUTO` `<id>` 書式検査および `check_override_trailing: bool = True` 引数を実装して `_lib/markers.py` の `validate_markers()` と完全一致させた。
- `template/management/scripts/_lib/markers.py` の `validate_markers()` へ `check_override_trailing: bool = True` を追加し、`replace_managed_block_preserve_eol()` および `remove_managed_block_preserve_eol()` の既定値を `check_override_trailing=False` とした。
- `CLAUDE.md`（`agents_sync.py`・`doctor.py` Category 5・`install.py`・`upgrade.py`）および `AGENTS.md`（`doctor.py` Category 5・`upgrade.py`）の 2 領域では `check_override_trailing=False` を指定して 4 箇所の検証条件を統一し、`sync_agents.py` の末尾追記・再同期・無効化除去による自己破損を防止した。
- `SKILL.md` 系（`agents_sync.py`・`doctor.py` Category 5・`upgrade.py` `_strip_override_block_for_upgrade()`・`_lib/markers.py` オーバーレイ操作）は従来どおり `check_override_trailing=True` を維持した。
- `tests/test_lib.py`（`html_marker_samples` への不正 `<id>` および `AICO:OVERRIDE:END` 以降テキスト追加と両モード一致検証）・`tests/test_lifecycle.py`・`tests/test_daily_scripts.py` に事前停止および自己破損防止テストを追加した。
- 作業ブランチ未コミットであり、独立再確認後にコミット予定である。

## 独立再確認結果

- **判定**：解消（`status: done` へ更新）
- **照合・検証結果**：
  - `installer/install.py:42,548-660` および `installer/upgrade.py:49,934-1046` に `SLUG_RE` と `check_override_trailing: bool = True` が追加され、`_lib/markers.py:75-212` の `validate_markers()` と一致した。
  - Python 実測（20 入力 × `check_override_trailing` 両値＝40 ケース）で 3 実装の不一致は 0 件であり、`AUTO_BEGIN_RE` が改行を含まないため `re.match` の `$` による末尾 `\n` 誤通過も発生しないことを確認した。
  - `CLAUDE.md`（`agents_sync.py:1178`・`doctor.py:982`・`install.py:862`・`upgrade.py:1518,1530`）・`AGENTS.md`（`doctor.py:968,970`・`upgrade.py:648,671`）・`replace_managed_block_preserve_eol()` / `remove_managed_block_preserve_eol()`（`_lib/markers.py:340,364`）が `check_override_trailing=False` で統一されていることを確認した。
  - `SKILL.md` 系（`agents_sync.py:827,918`・`doctor.py:1122`・`upgrade.py:1056`）は既定 `check_override_trailing=True` を維持し、`docs/03.spec/06.skills.md:90` と整合している。
  - `AICO:OVERRIDE` 共存および `AICO:OVERRIDE:END` 以降テキストありの `CLAUDE.md` に対する末尾追記→再同期→無効化除去で自己破損が生じないことを Python 実測・関連回帰テストで確認した。
  - 関連テスト（`tests.test_lib`・`tests.test_user_guide` 104 件、`tests.test_lifecycle` 変更・追加 8 件、`tests.test_daily_scripts` 変更・追加 10 件、計 122 件）が全件通過した。
  - 補足（差し戻し不要）：`plan.md:86` は `SLUG_RE` および `check_override_trailing` 引数を明記していないが、実装・テスト・仕様書間で整合している。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）環境検証、全件テストスイート一括再実行、Claude Code 実機検証（AC 2）の再実行
