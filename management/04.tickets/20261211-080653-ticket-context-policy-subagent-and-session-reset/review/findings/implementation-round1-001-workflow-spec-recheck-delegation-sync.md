---
id: implementation-round1-001-workflow-spec-recheck-delegation-sync
title: 03.workflow.md の独立再確認（2.3 節）に案 3-1 のワーカー委譲・サマリ返却が反映されていない
status: done
created: 2026-12-12 01:44:41
updated: 2026-12-12 02:01:24
severity: minor
reviewer: worker-middle
---

# 03.workflow.md の独立再確認（2.3 節）に案 3-1 のワーカー委譲・サマリ返却が反映されていない

## 対象

* `docs/03.spec/03.workflow.md`（L102-L106、参考：L92-L94）
* 比較基点：`6db81a1873eac282e2516007d5e92331eb8ce271`（`main`）

## 指摘内容と根拠

同ファイルの `### 2.2. 独立レビューの実施と記録`（L92-L94）では、案 3-1 に合わせて許可編集範囲を対象配下の `review/` へ限定し、ワーカーへレビューから指摘作成・一覧更新までを一貫委譲して親セッションへは件数・重要度・1 行サマリ・実行環境・未確認事項のみを返却する手順へ更新されている。  
一方、後続の `### 2.3. 人間選別・修正・独立再確認` の手順 3〜4（L102-L106）では旧記述のまま残っており、`docs/03.spec/06.skills.md`（`aico-review-recheck`）および `template/.agents/skills/aico-review-recheck/SKILL.md` の「`review/` 限定の編集許可・ワーカー完結・親への件数と 1 行サマリ返却・親による `phase_status` 更新」と非対称になっている。

推奨修正案：`docs/03.spec/03.workflow.md` の `2.3` 節手順 3〜4 も `2.2` 節および `06.skills.md` と揃え、許可編集範囲を `review/` へ限定してワーカーへ再確認・実施記録追記・指摘一覧再生成までを一貫委譲し、親セッションが返却サマリを受けて `phase_status` 更新を行う旨を明記する。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`）
* **理由**：`2.2` 節および `06.skills.md`（`aico-review-recheck`）と案 3-1 の役割分担記述を整合させるため。

## 修正内容

* `docs/03.spec/03.workflow.md` の `### 2.3. 人間選別・修正・独立再確認` 手順 3〜4 を、`2.2` 節および `docs/03.spec/06.skills.md`（`aico-review-recheck`）と揃えて、許可編集範囲を対象配下の `review/` へ限定した独立ワーカーへの一貫委譲・1 行サマリ返却・親セッションによる `phase_status` 更新を明記する内容へ修正した。
* 関連コミット：作業ブランチ上の未コミット変更（クローズ時に一括コミット予定）
* 検証結果：`python3 -m unittest discover -s tests -v` 全 53 件 OK（30.963s）

## 独立再確認結果

* **判定**：解消（新規指摘なし）
* **確認根拠**：`docs/03.spec/03.workflow.md`（L102-L106）が `2.2` 節・`docs/03.spec/06.skills.md`（`aico-review-recheck`）・`template/.agents/skills/aico-review-recheck/SKILL.md` と矛盾なく整合していることを独立コンテキスト（`worker-middle`）で実物照合した。
* **実行環境**：Linux / `worker-middle`（読み取り専用）による対象ファイルおよび `git diff`（比較基点 `6db81a1`）の実物照合（テスト 53 件 OK は修正時に親側で実行済み）
* **未確認事項**：再確認ワーカー単体での自動テスト再実行および対象範囲外ドキュメントの横断確認は未実施
