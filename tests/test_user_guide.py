"""Tests ensuring docs/04.user-guide/ and template/management/01.manual/ stay identical and self-contained."""

from __future__ import annotations

import ast
import os
import re
import sys
import unittest
from collections.abc import Iterator
from pathlib import Path

from tests.helpers import REPO_ROOT, git

SCRIPTS_DIR = REPO_ROOT / "template" / "management" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _lib.fs import check_utf8_lf
from _lib.markdown_links import check_markdown_structure, extract_relative_links
from _lib.markers import extract_managed_block, validate_markers

EXPECTED_GUIDES = [
    "01.getting-started.md",
    "02.tutorial.md",
    "03.cheatsheet.md",
    "04.user-guide.md",
    "05.worker-models.md",
    "06.pr-only-workflow.md",
    "index.md",
]
FORBIDDEN_TERMS = ("正本", "非侵襲")

CORE_SKILLS_DIR = REPO_ROOT / "template" / ".agents" / "skills"
OPTIONAL_SKILLS_DIR = REPO_ROOT / "template" / "management" / "templates" / "optional-skills"

# 統合ポリシーによって正しさが変わる語（統合ブランチでの実行、全体一覧・ダッシュボードの更新、ローカルマージ）
POLICY_DEPENDENT_RE = re.compile(r"統合ブランチ|integration_branch|一覧|ダッシュボード|rebuild_indexes\.py|ローカルマージ")
FULL_REBUILD_RE = re.compile(r"rebuild_indexes\.py")
# 上の語を含んでいても、どちらの統合ポリシーでも正しい言い回し。該当部分だけを除いてから判定する
POLICY_NEUTRAL_PHRASES = {
    "差分の比較先としての統合ブランチ（どちらのポリシーでも同じ）": (
        r"統合ブランチとの(?:差分| `git diff`)",
        r"統合ブランチから分岐した後の(?:差分（)?`git diff <統合ブランチ>\.\.\.HEAD`",
        r"比較先ブランチ（省略時は `aico-manifest\.json` の `integration_branch`）",
    ),
    "ローカルの統合ブランチを最新にすること（どちらのポリシーでも同じ）": (
        r"ローカルの統合ブランチを最新にする（`AGENTS\.md` の「統合ブランチの最新化」）",
    ),
    "記録の状態を読む先としての統合ブランチ（どちらのポリシーでも同じ）": (
        r"最新の統合ブランチの記録で確かめる(?:（`git show <統合ブランチ>:<パス>` で、切り替えずに読める）)?",
        r"統合ブランチの記録で `open` の子も",
        r"統合ブランチや別のブランチにある子",
        r"統合ブランチにある、そのブランチのチケットの `status`",
    ),
    "review/index.md の指摘一覧（対象の記録と同じブランチで更新する）": (
        r"rebuild_indexes\.py --scope reviews",
        r"指摘一覧",
        r"指摘記録・一覧更新",
        r"一覧に残っている場合は、レビューの手順が途中で止まっている",
    ),
    "反映の方法を、直後の子項目で統合ポリシー別に示す導入文": (r"中止の記録を、統合ブランチへ反映する。$",),
    "1 件の記録や報告の中だけで使う一覧": (
        r"一覧化",
        r"(?:ステップ|サマリ|ノート|添付物|チケット候補|設計書・仕様書|指摘 ID |各指摘の判断|`ERROR` )一覧",
    ),
    "Git サーバーとリポジトリの一覧（AIco が更新しない）": (r"PR / MR 一覧", r"作業ブランチの一覧"),
    "doctor.py の検査項目と修復コマンドの紹介（実行するブランチは直後の手順で示す）": (
        r"一覧鮮度",
        r"修復コマンド（`sync_agents\.py`、`rebuild_indexes\.py`、",
    ),
    "作業ブランチで全体一覧を更新しないこと（どちらのポリシーでも同じ）": (
        r"全体一覧 `management/index\.md` 等は作業ブランチ上で更新しない",
    ),
    "任意スキルを使わなくてよいプロジェクトの例": (r"ローカルマージ運用や複数の PR/MR テンプレートを使い分けるプロジェクト",),
}
POLICY_NEUTRAL_RE = re.compile("|".join(pat for pats in POLICY_NEUTRAL_PHRASES.values() for pat in pats))

AGENTS_MD = "template/AGENTS.md"
POLICY_BRANCHING = "docs/02.policy/05.branching.md"
SPEC_RECORDS = "docs/03.spec/02.records-and-templates.md"
SPEC_WORKFLOW = "docs/03.spec/03.workflow.md"
SPEC_BRANCHING = "docs/03.spec/04.branching.md"
SPEC_SKILLS = "docs/03.spec/06.skills.md"
SPEC_SCRIPTS = "docs/03.spec/07.scripts.md"
GUIDE_TUTORIAL = "docs/04.user-guide/02.tutorial.md"
GUIDE_COMMON = "docs/04.user-guide/04.user-guide.md"
GUIDE_PR_ONLY = "docs/04.user-guide/06.pr-only-workflow.md"
# 要となる語に続けて、同じ文節の中で否定しているもの（例：「コミットする必要はない」）。よく使う言い方だけを対象にする
NEGATION_AFTER_RE = re.compile(
    r"[^。、（）()|\n]*?(?:必要(?:は|が|も|では)?(?:な[いく]|ありません)|不要|べきでは|わけでは|とは限ら|なくても?(?:よい|構わない|構いません))"
)


def _states_rule(pattern: str, text: str) -> bool:
    """text が、pattern の決まりを述べているか。要となる語があっても、続けて否定していれば述べていないとみなす。"""
    m = re.search(pattern, text, re.MULTILINE)
    return m is not None and not NEGATION_AFTER_RE.match(text, m.end())


# 複数の文書へ重複して書いている決まりと、それを書いている箇所（スキル名または文書のパス, 見出し, 要となる語の正規表現）。
# 言い回しを揃える必要はない。決まりの内容を変えるときは、同じ決まりに挙げた箇所をすべて直す
SHARED_RULES = {
    "pr-only の統合ブランチでは何も変更しない": (
        (AGENTS_MD, "## 1. 基本原則とガードレール", r"統合ブランチでは何も変更せず"),
        (SPEC_BRANCHING, "### 2.2. PR 型（`pr-only`）", r"統合ブランチでの直接編集および変更系スクリプトの実行を禁止する"),
        (GUIDE_PR_ONLY, "### 統合ブランチでは何も変更しない", r"^\| \*\*統合ブランチ\*\* \|[^|]*\| 何も変更しない"),
        (GUIDE_COMMON, "### PR 型（`pr-only`）の場合", r"\*\*統合ブランチ\*\*：何も変更しません"),
    ),
    "ブランチを切り替える前に、途中の変更をコミットする（両方の統合ポリシー）": (
        (AGENTS_MD, "## 1. 基本原則とガードレール", r"先に、人間の了承を得て、未コミットの変更をその作業のブランチへコミットする"),
        (POLICY_BRANCHING, "### 4.1. 並行作業時の衝突防止", r"切り替える前に、未コミットの変更をその作業のブランチへコミットする"),
        (SPEC_BRANCHING, "### 6.1. 並行作業時の衝突防止とエスカレーション", r"未コミットの変更をその作業のブランチへコミットすること"),
        (GUIDE_PR_ONLY, "## 2. PR 型の基本ルール", r"切り替える前に、変更をその作業のブランチへコミットしておきます"),
        (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"切り替える前に、途中の変更をその作業のブランチへコミットしてください"),
        # 作業中の ADR を先に統合する場合（pr-only）
        ("aico-create-adr", "### 作業中の ADR を先に統合する場合（`pr-only`）", r"^1\. 作業途中の変更を作業ブランチへコミットし、"),
        (SPEC_BRANCHING, "#### 共有記録・管理作業", r"^1\. 作業途中の変更を作業ブランチへコミットし、"),
        (SPEC_SKILLS, "#### `aico-create-adr`", r"作業途中の変更をコミットしてから管理用ブランチへ切り替えて作成し"),
        (GUIDE_PR_ONLY, "### 作業中の ADR を先に統合する", r"^1\. 作業途中の変更を、作業ブランチへコミットします"),
        # 途中で区切って閉じるために、統合ブランチで後続チケットを起票する場合（local-update）
        ("aico-ticket-close", "### 3. 途中で区切って閉じる場合", r"作業途中の変更をコミットしてから、統合ブランチへ切り替えて起票"),
        (SPEC_BRANCHING, "### 3.3. 途中で区切って閉じる場合（両方の統合ポリシーに共通）", r"作業途中の変更をコミットしてから統合ブランチへ切り替え、起票"),
        (GUIDE_COMMON, "### 手順", r"作業途中の変更をコミットしてから統合ブランチへ切り替え、起票"),
        # 分岐した統合ブランチを取り込む場合（local-update）
        (AGENTS_MD, "## 1. 基本原則とガードレール", r"途中の変更をコミットし、統合ブランチ上で取り込む"),
        (SPEC_BRANCHING, "## 3. 起票から統合までの手順", r"途中の変更をコミットし、統合ブランチ上で取り込んでから進める"),
        (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"途中の変更をコミットしてから統合ブランチへ切り替え、"),
        # 着手済みのチケットを中止して、統合ブランチへ反映する場合（local-update）
        ("aico-ticket-cancel", "### 1. 中止確定", r"統合ブランチへ切り替える前に、[^。]*未コミットの変更を作業ブランチへコミットする"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"統合ブランチへ切り替える前に、[^。]*未コミットの変更を作業ブランチへコミットする"),
    ),
    "ブランチの作成・統合ブランチの取り込み・変更ファイルの更新は、ローカルの統合ブランチを最新にしてから行う（両方の統合ポリシー）": (
        (AGENTS_MD, "## 1. 基本原則とガードレール", r"チケットの変更ファイルを更新する前に、ローカルの統合ブランチを最新にする"),
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"先に、ローカルの統合ブランチを最新にする.*続けて `update_changed_files\.py` を実行し"),
        ("aico-create-adr", "### 作業中の ADR を先に統合する場合（`pr-only`）", r"最新の統合ブランチを取り込む"),
        (SPEC_BRANCHING, "## 3. 起票から統合までの手順", r"次の操作の前に、ローカルの統合ブランチを最新にすること"),
        (SPEC_BRANCHING, "#### 共有記録・管理作業", r"最新の統合ブランチを取り込む"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"先に、ローカルの統合ブランチを最新にする"),
        (GUIDE_PR_ONLY, "### ブランチは最新の統合ブランチから作り、短い期間で統合する", r"取り込むときや、変更ファイルの一覧を更新するときも、先に手元の統合ブランチを最新にします"),
        (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"変更ファイルの一覧を更新する前に、手元の統合ブランチを[^。]*最新にしてください"),
        # 完了後の軽い修正で、変更ファイルを更新する場合（両方の統合ポリシー）
        ("aico-ticket-close", "### 4. 完了後に PR / MR で修正を求められた場合", r"ローカルの統合ブランチを最新にしてから（`pr-only`・`local-update` のどちらでも行う）、`update_changed_files\.py` で"),
        (SPEC_BRANCHING, "### 3.4. 完了後に PR / MR で修正を求められた場合（両方の統合ポリシーに共通）", r"ローカルの統合ブランチを最新にしてから、`update_changed_files\.py` で"),
        (GUIDE_PR_ONLY, "### PR / MR で修正を求められたとき", r"`git fetch origin main:main` で手元の統合ブランチを最新にしてから、`tools/aico update_changed_files "),
    ),
    "作業ブランチを PR / MR で統合する前に、統合ブランチの未 push のコミットを push する（local-update）": (
        (AGENTS_MD, "## 1. 基本原則とガードレール", r"^    - \*\*`local-update`\*\*：.*作業ブランチを PR / MR で統合する場合は、その前に、統合ブランチの push を人間に案内する"),
        (SPEC_BRANCHING, "## 3. 起票から統合までの手順", r"^- \*\*`local-update` で、作業ブランチを PR / MR で統合する場合\*\*：PR / MR を出す前に、統合ブランチの push を人間に案内する"),
        (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"\*\*直接コミット型で、作業ブランチを PR / MR で統合する場合\*\*：PR / MR を出す前に、手元の統合ブランチを push してください"),
    ),
    "直接コミット型から PR 型へ切り替える前に、統合ブランチの未 push のコミットを push する": (
        (SPEC_BRANCHING, "### 4.1. `local-update` → `pr-only`", r"未 push のコミットがある場合は、先に push する"),
        (GUIDE_PR_ONLY, "### 直接コミット型から PR 型へ", r"push していないコミットがあれば、先に push しておきます"),
    ),
    "切り替える前に push できない場合は、未 push のコミットを別のブランチへ移して先に統合し、作業ブランチを付け替える": (
        (SPEC_BRANCHING, "### 4.1. `local-update` → `pr-only`", r"別のブランチへ移し、切替とは別の PR / MR で先に統合する"),
        (SPEC_BRANCHING, "### 4.1. `local-update` → `pr-only`", r"`git branch -m <移動先>`.*`git switch -c <統合ブランチ> origin/<統合ブランチ>`"),
        (SPEC_BRANCHING, "### 4.1. `local-update` → `pr-only`", r"作業ブランチは、[^。]*付け替える（`git rebase --onto <統合ブランチ> <移動先> <作業ブランチ>`）"),
        (GUIDE_PR_ONLY, "#### 統合ブランチがすでに保護されていて push できない場合", r"別のブランチへ移し、切替とは別の PR / MR で先に統合します"),
        (GUIDE_PR_ONLY, "### ブランチは最新の統合ブランチから作り、短い期間で統合する", r"「統合ブランチがすでに保護されていて push できない場合」の手順 1〜3 と同じです"),
        (GUIDE_PR_ONLY, "#### 統合ブランチがすでに保護されていて push できない場合", r"git branch -m (\S+)\n.*git push -u origin \1\n.*git switch -c main origin/main$"),
        (GUIDE_PR_ONLY, "#### 統合ブランチがすでに保護されていて push できない場合", r"git branch -m (\S+)\n[\s\S]*作業ブランチがあれば、統合ブランチ[^。]*付け替えます[\s\S]*git rebase --onto main \1 \S+$"),
    ),
    "統合ブランチに未 push のコミットがあり、リモートと分岐していれば、merge を勧める。rebase なら作業ブランチも付け替える（local-update）": (
        (AGENTS_MD, "## 1. 基本原則とガードレール", r"（`git merge origin/<統合ブランチ>` を勧める。rebase の場合は、未 push のコミットを含む作業ブランチも、統合ブランチの上へ rebase する）"),
        (SPEC_BRANCHING, "## 3. 起票から統合までの手順", r"^  - \*\*merge（推奨）\*\*：`git merge origin/<統合ブランチ>` を実行する"),
        (SPEC_BRANCHING, "## 3. 起票から統合までの手順", r"^  - \*\*rebase\*\*：.*それを含む作業ブランチも、統合ブランチの上へ rebase する"),
        (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"\*\*直接コミット型\*\*：.*`git merge origin/main` で取り込んでください"),
        (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"rebase で取り込む場合は、作業ブランチも統合ブランチの上へ rebase します"),
    ),
    "統合ブランチに未 push のコミットがあれば、進めずに人間に確認する（pr-only）": (
        (AGENTS_MD, "## 1. 基本原則とガードレール", r"^    - \*\*`pr-only`\*\*：.*進めずに人間に確認する"),
        (SPEC_BRANCHING, "## 3. 起票から統合までの手順", r"^- \*\*`pr-only`\*\*：.*進めずに、扱いを人間に確認する"),
        (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"\*\*PR 型\*\*：.*そのまま進めずに、扱いを先に決めてください"),
        (GUIDE_PR_ONLY, "### ブランチは最新の統合ブランチから作り、短い期間で統合する", r"^何か表示される場合は、.*扱いを先に決めてください"),
    ),
    "最新化のコマンドが成功しても、統合ブランチに直接のコミットがないことを確かめる（pr-only）": (
        (AGENTS_MD, "## 1. 基本原則とガードレール", r"^    - \*\*`pr-only`\*\*：.*`git log origin/<統合ブランチ>\.\.<統合ブランチ>` でも確かめる"),
        (SPEC_BRANCHING, "## 3. 起票から統合までの手順", r"^- \*\*`pr-only`\*\*：.*`git log origin/<統合ブランチ>\.\.<統合ブランチ>` でも確かめる"),
        (GUIDE_PR_ONLY, "### ブランチは最新の統合ブランチから作り、短い期間で統合する", r"`git log origin/main\.\.main` で、手元の統合ブランチに直接のコミットがないことを確かめます"),
        (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"\*\*PR 型\*\*：.*`git log origin/main\.\.main` で何か表示される場合は"),
    ),
    "統合ブランチに未 push のコミットがあっても、リモートだけにあるコミットがなければ進め、あれば人間に確認して取り込む（local-update）": (
        (AGENTS_MD, "## 1. 基本原則とガードレール", r"リモートだけにあるコミットがなければ、そのまま進める"),
        (AGENTS_MD, "## 1. 基本原則とガードレール", r"^    - \*\*`local-update`\*\*：.*あれば、人間に確認したうえで"),
        (SPEC_BRANCHING, "## 3. 起票から統合までの手順", r"リモートだけにあるコミットがなければ、[^。]*進めてよい"),
        (SPEC_BRANCHING, "## 3. 起票から統合までの手順", r"^- \*\*`local-update`\*\*：.*あれば、人間に確認したうえで"),
    ),
    "ADR を先に統合する間の残りの作業は、plan.md のステップに書く（pr-only）": (
        ("aico-create-adr", "### 作業中の ADR を先に統合する場合（`pr-only`）", r"コミットする前に、`plan\.md` へ、未完了のステップとして[^。]*を加える"),
        (SPEC_BRANCHING, "#### 共有記録・管理作業", r"コミットする前に、`plan\.md` へ、未完了のステップとして[^。]*を加える"),
        ("aico-create-adr", "### 作業中の ADR を先に統合する場合（`pr-only`）", r"^5\. .*本文のリンクを記録し、手順 ?1 ?で加えたステップを `- \[x\]` にする"),
        (SPEC_BRANCHING, "#### 共有記録・管理作業", r"^5\. .*本文のリンクを記録し、手順 ?1 ?で加えたステップを `- \[x\]` にする"),
    ),
    "1 PR 完結では、作業ブランチで起票する": (
        ("aico-create-ticket", "### `pr-only` でのブランチの準備", r"^\| \*\*1 PR 完結\*\*[^|]*\| 新しい作業ブランチ \|"),
        (SPEC_BRANCHING, "#### 基本形（1 PR 完結）", r"作業ブランチ上でチケットを作成"),
        (SPEC_SKILLS, "#### `aico-create-ticket`", r"1 PR 完結では作業ブランチ"),
        (GUIDE_PR_ONLY, "### Step 1：作業ブランチを作って起票する", r"作業ブランチを作り、その上でチケットを作成"),
    ),
    "1 PR 完結で起票済み（未統合）なら、統合を待たずに同じ作業ブランチで着手する": (
        ("aico-ticket-start", "## 前提条件", r"1 PR 完結で起票済みの場合.*最新の統合ブランチに対象チケットの記録がなく.*：そのブランチへ切り替えて着手する"),
        (SPEC_SKILLS, "#### `aico-ticket-start`", r"1 PR 完結で起票済みの場合.*最新の統合ブランチに対象チケットの記録がなく.*：そのブランチへ切り替えて着手する"),
        (GUIDE_PR_ONLY, "### Step 2：着手合意から実装・レビューまで進める", r"新しいブランチを作らず、起票に使った作業ブランチで続け"),
    ),
    "起票のみの先行マージでは、統合された後に着手する": (
        ("aico-ticket-start", "## 前提条件", r"未統合の場合は[^。]*統合された後に着手する"),
        (SPEC_BRANCHING, "#### 許容形（起票のみ先行マージ）", r"PR / MR の統合後に着手する"),
        (SPEC_SKILLS, "#### `aico-ticket-start`", r"未統合の場合は[^。]*統合された後に着手する"),
        (GUIDE_PR_ONLY, "### PR / MR を出す時期と、統合を待つ場面", r"^\| 起票のみの先行マージ.*\*\*着手する前に待つ\*\*"),
        (GUIDE_PR_ONLY, "### 未着手の課題をチームで共有する", r"\*\*統合が終わってから\*\*、`/aico-ticket-start` で着手"),
    ),
    "起票を先に統合した後は、起票に使った作業ブランチを使わず、作り直して着手する（pr-only）": (
        ("aico-ticket-start", "## 前提条件", r"起票に使った作業ブランチが残っている場合は、.*ほかに残す変更がないことを確かめ、人間の了承を得て削除し.*作り直す"),
        (SPEC_BRANCHING, "#### 許容形（起票のみ先行マージ）", r"起票に使った作業ブランチが残っている場合.*そのまま使わず、削除してから作成し直す"),
        (SPEC_SKILLS, "#### `aico-ticket-start`", r"起票に使った作業ブランチが残っている場合は、そのまま使わず、ほかに残す変更がないことを確かめ、人間の了承を得て削除し.*作り直す"),
    ),
    "作業中に生じた後続チケットは、同じ作業ブランチで起票する": (
        ("aico-create-ticket", "### `pr-only` でのブランチの準備", r"^\| \*\*作業中に生じた後続チケット\*\* \| 現在の作業ブランチ \|"),
        (SPEC_BRANCHING, "#### 作業中に生じた後続チケットと ADR", r"作業中のチケットと同じ作業ブランチで新規作成し"),
        (SPEC_SKILLS, "#### `aico-create-ticket`", r"作業中に生じた後続チケットは、現在の作業ブランチで起票する"),
        (GUIDE_PR_ONLY, "### 統合ブランチでは何も変更しない", r"^\| \*\*作業ブランチ\*\* \|.*作業中に必要になった ADR と後続チケットの作成"),
        (GUIDE_PR_ONLY, "### 作業中に ADR や後続チケットが必要になったとき", r"作業中のチケットと同じ作業ブランチで作り"),
        (GUIDE_COMMON, "### PR 型（`pr-only`）の場合", r"\*\*作業ブランチ\*\*：.*後続チケットも、同じブランチで作ります"),
    ),
    "作業中に生じた後続チケットには、作業中のチケットが統合された後に着手する": (
        ("aico-create-ticket", "## 報告形式", r"後続チケットでは、PR / MR の統合後に着手する"),
        (SPEC_BRANCHING, "#### 作業中に生じた後続チケットと ADR", r"作業中のチケットが統合された後に着手する"),
        (SPEC_SKILLS, "#### `aico-create-ticket`", r"後続チケットでは、PR / MR の統合後に着手する"),
        (GUIDE_PR_ONLY, "### PR / MR を出す時期と、統合を待つ場面", r"^\| 作業中に作った後続チケット \|.*\*\*後続チケットに着手する前に待つ\*\*"),
        (GUIDE_PR_ONLY, "### 作業中に ADR や後続チケットが必要になったとき", r"着手は、作業中のチケットが統合された後です"),
    ),
    "未マージの記録は、同じブランチで起票して参照する": (
        ("aico-create-ticket", "### `pr-only` でのブランチの準備", r"未マージの記録は、別のブランチでの起票から参照できない"),
        (SPEC_BRANCHING, "#### 未マージの記録を参照する起票", r"参照する記録と同じブランチで起票し"),
        (SPEC_SKILLS, "#### `aico-create-ticket`", r"未マージの.*を参照する場合は、その管理用ブランチで起票して先行マージする"),
        (GUIDE_PR_ONLY, "### 未統合の記録を参照する場合は、同じブランチで作る", r"まだ統合していない記録は、別のブランチから参照できません"),
    ),
    "1 PR 完結で進めている親の作業ブランチでは、子チケットを起票しない": (
        ("aico-create-ticket", "### `pr-only` でのブランチの準備", r"親の作業ブランチでは、子を起票しない"),
        (SPEC_BRANCHING, "#### 未マージの記録を参照する起票", r"親チケットの作業ブランチでは、子チケットを起票しないこと"),
        (GUIDE_PR_ONLY, "### 親子チケットに分ける", r"親チケットのブランチで、子チケットを起票しないでください"),
    ),
    "チケットの記録だけを、先に統合しない（両方の統合ポリシー）": (
        ("aico-ticket-close", "### 3. 途中で区切って閉じる場合", r"チケットの記録だけを先に統合しない"),
        (POLICY_BRANCHING, "### 3.2. 一体管理の堅持と「区切って閉じる」方針", r"記録だけを統合ブランチへ先行マージしてはならない"),
        (SPEC_WORKFLOW, "### 3.1. 中断時の記録義務", r"記録だけを統合ブランチへ先に統合してはならない"),
        (SPEC_BRANCHING, "### 3.3. 途中で区切って閉じる場合（両方の統合ポリシーに共通）", r"記録だけを統合ブランチへ先行マージしてはならない"),
        (GUIDE_COMMON, "## 7. 途中で区切って閉じる", r"記録だけを、先に統合ブランチへ取り込むことはしません"),
        (GUIDE_PR_ONLY, "### 途中で区切って閉じるとき", r"記録だけを先に統合することは、PR 型でも行いません"),
    ),
    "親チケットを完了・中止するときは、children だけに頼らず、parent に親の ID を持つ記録から子を探す（両方の統合ポリシー）": (
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"`children` だけに頼らず、`parent` に本チケットの ID を持つ記録を、次の 2 つのコマンドの両方で探す"),
        ("aico-ticket-cancel", "### 1. 中止確定", r"`children` だけに頼らず、`parent` に本チケットの ID を持つ記録を、次の 2 つのコマンドの両方で探す"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"`children` だけに頼らず、`parent` に本チケットのIDを持つ記録を探して確かめる（探し方は `aico-ticket-cancel` と同じ）"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"`children` だけに頼らず、`parent` に本チケットのIDを持つ記録を、次の2つのコマンドの両方で探す"),
    ),
    "子を探す前に、リモートがあれば git fetch する。別の clone から push された子は、それまで見つからない（両方の統合ポリシー）": (
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"子の有無\*\*：.*リモートがある場合は、先に `git fetch` する"),
        ("aico-ticket-cancel", "### 1. 中止確定", r"2 つ目は、すべてのブランチを調べる。.*リモートがある場合は、先に `git fetch` する"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"すべてのブランチ：.*リモートがある場合は、先に `git fetch` する"),
    ),
    "親チケットを完了するときの子の結果は、最新の統合ブランチの記録で確かめる（両方の統合ポリシー）": (
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"子の結果\*\*：最新の統合ブランチの記録で確かめる"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"子の結果は、最新の統合ブランチの記録で確かめる"),
    ),
    "子が着手済みかどうかは、子の作業ブランチの記録と PR / MR 一覧で確かめる（両方の統合ポリシー）": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"`open` の子も、別のブランチで着手済みのことがある。子の `branch` に記録された作業ブランチの記録と、PR / MR 一覧で確かめる"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"`open` の子も、別のブランチで着手済みのことがある。子の `branch` に記録された作業ブランチの記録と、PR / MR 一覧で確かめる"),
        (SPEC_BRANCHING, "#### 中止", r"（`open`）の子も、別のブランチで着手済みのことがある。子の `branch` に記録された作業ブランチの記録と、PR / MR 一覧で、実際の状態を確かめる"),
        (GUIDE_PR_ONLY, "## 7. チケットを中止する", r"未着手に見える子も、別のブランチで着手済みのことがあります。PR / MR の一覧と、子の作業ブランチの記録で確かめます"),
    ),
    "親を中止するとき、子も中止するか残すかは、人間が決める（両方の統合ポリシー）": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"子も中止するか残すかは、人間が決める。親と同じ理由で不要になった子は中止し、単独で価値がある子は残すことを目安とする"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"子も中止するか残すかは、人間が決める。親と同じ理由で不要になった子は中止し、単独で価値がある子は残すことを目安とする"),
        (GUIDE_PR_ONLY, "## 7. チケットを中止する", r"子も中止するか残すかを決めます。親と同じ理由で不要になった子は中止し、単独で価値がある子は残すのが目安です"),
    ),
    "着手済みの子は、その子の作業ブランチで中止する（両方の統合ポリシー）": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"着手済みの子は、その子の作業ブランチで中止する"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"着手済みの子は、その子の作業ブランチで中止する"),
        (SPEC_BRANCHING, "#### 中止", r"着手済みの子は、その子の作業ブランチで中止する"),
        (GUIDE_PR_ONLY, "## 7. チケットを中止する", r"着手済みの子は、その子の作業ブランチで中止します"),
    ),
    "子を中止するときは、その子の子も探す（両方の統合ポリシー）": tuple(
        (doc, heading, r"子を中止するときは、その子に子がないかも、同じ方法で確かめる")
        for doc, heading in (("aico-ticket-cancel", "### 1. 中止確定"), (SPEC_SKILLS, "#### `aico-ticket-cancel`"))
    ),
    "親子の起票だけがある未統合のブランチは、子も中止することに人間が合意すれば、まとめて破棄してよい（pr-only）": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"親子の起票だけがあるブランチも、子も中止することに人間が合意すれば、まとめて破棄してよい"),
        (SPEC_BRANCHING, "#### 中止", r"親子の起票だけがあるブランチも、子も中止することに人間が合意すれば、まとめて破棄してよい"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"`pr-only` で、ブランチに親子の起票だけがある場合は、まとめて破棄してよい"),
        (GUIDE_PR_ONLY, "## 7. チケットを中止する", r"親子の起票だけがあるブランチは、子も中止するなら、まとめて破棄しても構いません"),
    ),
    "完了・中止したチケットの現在地には、統合すると古くなる内容を書かない（両方の統合ポリシー）": (
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"`## 現在地` を完了状態へ更新する。統合した後は書き換えないため、.*統合すると古くなる内容は書かない"),
        ("aico-ticket-cancel", "### 1. 中止確定", r"`## 現在地` に中止理由を記録し.*統合した後は書き換えないため、.*統合すると古くなる内容は書かない"),
    ),
    "管理用ブランチは、最新の統合ブランチから作り、統合した後は使い回さない（pr-only）": (
        (AGENTS_MD, "## 1. 基本原則とガードレール", r"管理用ブランチ（最新の統合ブランチから作り、統合した後は使い回さない"),
        (SPEC_BRANCHING, "#### 共有記録・管理作業", r"最新の統合ブランチから管理用ブランチを作成・切替して実施し、PR / MR で統合する"),
        (GUIDE_PR_ONLY, "### ブランチは最新の統合ブランチから作り、短い期間で統合する", r"作業ブランチも管理用ブランチも、毎回、最新の統合ブランチから新しく作ります"),
    ),
    "未達成の AC を残して完了にしない。外した AC は DoD に残す（両方の統合ポリシー）": (
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"未達成の AC を残したまま完了にせず"),
        ("aico-ticket-close", "### 3. 途中で区切って閉じる場合", r"「後続チケットへ引き継いだ AC」の項目を加えて"),
        (SPEC_BRANCHING, "### 3.3. 途中で区切って閉じる場合（両方の統合ポリシーに共通）", r"「後続チケットへ引き継いだAC」の項目を加えて"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"未達成のACを残したまま完了にしない"),
        (GUIDE_COMMON, "### 未達成の AC の扱い", r"未達成の AC を残したまま、チケットを完了にはできません"),
        (GUIDE_COMMON, "### 手順", r"DoD の「後続チケットへ引き継いだ AC」に"),
    ),
    "区切って閉じるとき、修正中は再レビューを経て、クロージング中は状態を変えずに進める": (
        ("aico-ticket-close", "### 3. 途中で区切って閉じる場合", r"`phase_status: fixing` の場合は、先に `re-reviewing` へ更新する"),
        ("aico-ticket-close", "### 3. 途中で区切って閉じる場合", r"すでに `closing` の場合.*`phase_status` を変えずに次の手順へ進む"),
        (SPEC_BRANCHING, "### 3.3. 途中で区切って閉じる場合（両方の統合ポリシーに共通）", r"（`fixing`）からは.*先に `re-reviewing` へ更新する"),
        (SPEC_BRANCHING, "### 3.3. 途中で区切って閉じる場合（両方の統合ポリシーに共通）", r"すでに `closing` の場合.*`phase_status` を変えずに次の手順へ進む"),
    ),
    "クロージング中のレビューでは完了を確定せず、aico-ticket-close に委ねる": tuple(
        place
        for name in ("aico-review", "aico-review-triage", "aico-review-recheck")
        for place in (
            (name, "## 手順", r"`closing` の場合は変更せず、`aico-ticket-close` で完了を確定する"),
            (SPEC_SKILLS, f"#### `{name}`", r"`closing` の場合は変更せず、`aico-ticket-close` で完了を確定する"),
        )
    ),
    "指摘の修正だけのコミットは必須とせず、途中でコミットする場合は、検証を終えてから人間の了承を得る": tuple(
        (doc, heading, pattern)
        for doc, heading in (
            ("aico-review-fix", "## 手順"),
            (SPEC_WORKFLOW, "### 2.3. 人間選別・修正・独立再確認"),
            (SPEC_SKILLS, "#### `aico-review-fix`"),
        )
        for pattern in (
            r"修正だけのコミットは必須としない",
            r"途中でコミットする場合は、修正と検証を終えてから、人間の了承を得て行う",
        )
    ),
    "コミットしていない修正の「関連コミット」には比較基点を、修正概要には直した箇所を書く": tuple(
        (doc, heading, pattern)
        for doc, heading in (
            ("aico-review-fix", "## 手順"),
            (SPEC_RECORDS, "### 3.3. チケット（1チケット1フォルダ構成）"),
        )
        for pattern in (
            r"「未コミット（比較基点 `<ハッシュ>` からの差分）」と書く。後でコミットしても、書き直さなくてよい",
            r"は、修正概要に、直したファイルと箇所も書く。差分には、修正以外の変更も含まれるためである",
        )
    ),
    "レビューの比較基点には、差分の元になるコミットを書き、未コミットの変更も対象にした場合は (+uncommitted) を付ける": tuple(
        (doc, heading, r"レビューした差分の元になるコミットのハッシュを書き、未コミットの変更も対象にした場合は `\(\+uncommitted\)` を付ける")
        for doc, heading in (
            ("aico-review", "### 1. チケットおよび Runbook 実施記録：独立 AI レビュー（`review/` 管理あり）"),
            ("aico-review-recheck", "## 手順"),
            (SPEC_RECORDS, "### 3.3. チケット（1チケット1フォルダ構成）"),
        )
    ),
    "差し戻しの後の修正と再確認は、前回の内容を残したまま、日時を付けて追記する": (
        ("aico-review-fix", "## 手順", r"前回の内容を残したまま、日時を付けて追記する"),
        ("aico-review-recheck", "## 手順", r"前回の結果を残したまま、日時を付けて追記する"),
        (SPEC_RECORDS, "### 3.3. チケット（1チケット1フォルダ構成）", r"前回の内容を残したまま、日時を付けて追記する"),
        (SPEC_SKILLS, "#### `aico-review-recheck`", r"前回の結果を残したまま、日時を付けて追記する"),
    ),
    "Runbook 実施記録のレビューは in-progress のまま行い、未解決の指摘がなくなったら aico-runbook-run に戻って完了を確定する": (
        ("aico-runbook-run", "## 手順", r"`status` を `in-progress` にしたまま `aico-review` へ進み.*未解決の指摘が 0 件になった後に、本スキルに戻って"),
        (SPEC_SKILLS, "#### `aico-runbook-run`", r"`status` を `in-progress` にしたまま `aico-review` へ進み.*未解決の指摘が0件になった後に、本スキルに戻って"),
        (SPEC_WORKFLOW, "### 1.5. Runbook実施記録の完了", r"`status` を `in-progress` にしたまま行う。.*が0件になった後に、完了を確定する"),
        *(
            (doc, heading, rf"{when} `aico-runbook-run` に戻って完了を確定する")
            for name, when in (
                ("aico-review", r"0 ?件であれば"),
                ("aico-review-triage", r"全件見送りなら"),
                ("aico-review-recheck", r"未解決指摘が ?0 ?件になれば"),
            )
            for doc, heading in ((name, "## 手順"), (SPEC_SKILLS, f"#### `{name}`"))
        ),
    ),
    "Runbook の完了条件を満たしていない場合は、レビューの前に人間の判断を得て記録し、受け入れたものは引き継がない": tuple(
        (doc, heading, pattern)
        for doc, heading in (("aico-runbook-run", "## 手順"), (SPEC_SKILLS, "#### `aico-runbook-run`"))
        for pattern in (
            r"(?m)^ *3\. .*未検証の項目や、満たしていない完了条件がある場合は、人間へ判断を求め、判断結果と追跡先を記録する",
            r"(?m)^ *4\. .*人間が受け入れて、対応しないと決めたものは、引き継がない",
            r"(?m)^ *6\. .*本文の「次に行うこと」も、最新の内容に直す",
        )
    ),
    "Runbook 実施記録の完了を確定した後に、変更のコミットを案内する（pr-only では、PR / MR での統合も）": (
        ("aico-runbook-run", "## 手順", r"変更のコミットを案内する。`pr-only` では、続けて PR / MR での統合も案内する"),
        (SPEC_SKILLS, "#### `aico-runbook-run`", r"変更のコミットを案内する。`pr-only` では、続けて PR / MR での統合も案内する"),
        (SPEC_WORKFLOW, "### 1.5. Runbook実施記録の完了", r"完了を確定した後に、コミットしていない変更をコミットする。`pr-only` では、続けて PR / MR で統合する"),
    ),
    "作業中のチケットを参照すると、統合ブランチにある記録にも参照が加わる。競合したら aico-ticket-close の手順で解消する（local-update）": tuple(
        (doc, heading, rf"`local-update` で作業中のチケットを[^。]*すると、統合ブランチにある{target}の記録にも参照が加わる。.*競合した場合は、`aico-ticket-close` の手順で解消する")
        for name, target in (("aico-create-adr", "チケット"), ("aico-create-ticket", "親"))
        for doc, heading in ((name, "## 手順"), (SPEC_SKILLS, f"#### `{name}`"))
    ),
    "記録の frontmatter が競合したら、項目ごとに解消し、doctor.py で確かめる": tuple(
        (doc, heading, pattern)
        for doc, heading in (
            ("aico-ticket-close", "### 2. 統合ブランチ側（統合と一覧再生成、`local-update` のみ。手順 1 は `pr-only` でも行う）"),
            (SPEC_BRANCHING, "#### 統合するときに記録が競合した場合"),
        )
        for pattern in (
            r"片方だけが変えた項目は、変えた方の値を残す（例：.*`status` と `superseded_by` は、統合ブランチ側の値）",
            r"両方が変えた配列は、両方の ?ID ?を残す",
            r"両方が変えた `updated` は、新しい方を残す",
            r"解消した後は、`doctor\.py` で、相互参照の片側だけが残っていないことを確かめ、統合をコミットする。"
            r"一覧の鮮度の警告とリンク切れは、(?:この後の手順 2・3 で|その後に)直す",
        )
    ),
    "作業中に統合ブランチで作成した記録へリンクする前に、作業ブランチへ統合ブランチを取り込む（local-update）": (
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"作業中に統合ブランチで作成した記録（ADR・子チケットなど）へのリンク（`local-update`）：書く前に、人間の了承を得て途中の変更をコミットし、作業ブランチへ統合ブランチを取り込む"),
        (SPEC_BRANCHING, "### 3.1. 直接コミット型（`local-update`）", r"作業中に統合ブランチで作成した記録（ADR・子チケットなど）へリンクする場合は、先に、途中の変更をコミットして、作業ブランチへ統合ブランチを取り込む"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"`local-update` で、作業中に統合ブランチで作成した記録（ADR・子チケットなど）へリンクする場合は、先に、作業ブランチへ統合ブランチを取り込む"),
    ),
    "競合の解消は、統合か取り込みの途中に行い（pr-only でも行う）、一覧の再生成とリンクの確認は、統合した後に行う（local-update）": tuple(
        (doc, heading, pattern)
        for doc, heading in (("aico-ticket-close", "## 前提条件"), (SPEC_SKILLS, "#### `aico-ticket-close`"))
        for pattern in (
            r"ただし、(?:手順 1 |競合の解消)は、`pr-only` で、作業ブランチへ統合ブランチを取り込むときにも行う",
            r"競合の解消.*：作業ブランチを統合している途中、または、作業ブランチへ統合ブランチを取り込んでいる途中であること",
            r"一覧の再生成と、リンクの確認.*：対象チケットがすでに.*マージされ、? ?`status: done`（または `cancelled`）であること",
        )
    ),
    "PR / MR を出す前の取り込みで競合したら、記録は項目ごとに解消し、成果物は、仕様判断を人間へ確認したうえで取り込みをコミットした後に、検証・変更ファイル・DoD を更新し直す（pr-only）": (
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"\*\*`pr-only`\*\*：.*取り込むときに競合した場合は、次のとおりとする。\n *- 記録の frontmatter が競合した場合は、「2\. 統合ブランチ側」の手順 1 のとおり解消する"),
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"成果物が競合した場合は、解消する前に仕様判断を人間へ確認する。既存仕様と AC の範囲内であれば、`status: done` のまま解消して取り込みをコミットした後に、必要な検証をやり直し、`## 変更ファイル` と DoD を更新し直し、人間の承認を得てコミットする"),
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"仕様や AC 自体が変わる場合は、人間の承認を得て `update_frontmatter\.py --force` で `closing / working` へ戻し、「4\. 完了後に PR / MR で修正を求められた場合」と同様に、取り込みをコミットしたうえで `plan\.md` と AC の更新・必要な修正と検証・再確認を行い、完了を確定し直す"),
        ("aico-ticket-cancel", "### 1. 中止確定", r"競合した場合の扱いも、同じとする"),
        (SPEC_BRANCHING, "#### 基本形（1 PR 完結）", r"取り込むときに記録の frontmatter が競合した場合は、第3\.1節「統合するときに記録が競合した場合」と同じ方法で解消する"),
        (SPEC_BRANCHING, "#### 基本形（1 PR 完結）", r"取り込むときに成果物が競合した場合は、解消する前に仕様判断を人間へ確認する。既存仕様とACの範囲内であれば、`status: done` のまま解消して取り込みをコミットした後に、必要な検証をやり直し、`## 変更ファイル` と `## DoD（完了の定義）` を更新し直し、人間の承認を得てコミットする"),
        (SPEC_BRANCHING, "#### 基本形（1 PR 完結）", r"仕様やAC自体が変わる場合は、人間の承認を得て `update_frontmatter\.py --force` で `closing / working` へ戻し、第3\.4節と同様に、取り込みをコミットしたうえで `plan\.md` とACの更新・修正と検証・再確認を行い、完了を確定し直す"),
        (SPEC_BRANCHING, "#### 中止", r"競合した場合の扱いも、同じとする"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"取り込むときに競合した場合の扱いも含めて、`04`章3\.2節に従う（成果物が競合した場合は解消前に仕様判断を人間へ確認し、既存仕様内なら `status: done` のまま検証・更新、仕様・AC 変更時は `--force` で `closing / working` へ戻して `04`章3\.4節同様に接続する）"),
        (GUIDE_PR_ONLY, "### Step 3：完了を確定して PR / MR を出す", r"成果物が競合した場合は、解消する前に仕様判断を人間へ確認します。既存仕様と AC の範囲内であれば完了のまま取り込みをコミットした後に検証・変更ファイル・DoD を更新し直し、仕様や AC 自体が変わる場合は完了を取り消して（「PR / MR で修正を求められたとき」と同様）更新・再確認・完了の確定し直しを行います"),
    ),
    "統合を案内するときに、競合の直し方の場所も示す（local-update）": (
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"競合した場合は、「2\. 統合ブランチ側」の手順 1 のとおり解消する"),
    ),
    "アーカイブする前に、実行するブランチを最新にする（pr-only では、管理用ブランチへ統合ブランチも取り込む）": tuple(
        (doc, heading, pattern)
        for doc, heading in (("aico-archive", "## 手順"), (SPEC_SKILLS, "#### `aico-archive`"))
        for pattern in (
            r"^ *1\. アーカイブを実行するブランチを最新にする",
            r"リモートがある場合は、先に `git fetch` する。.*続けて、ローカルの統合ブランチを最新にする",
            r"`pr-only` では、さらに、統合ブランチを管理用ブランチへ取り込む",
        )
    ),
    "アーカイブする前に、参照を加えたか対象記録を変えた未統合のブランチを探し、あれば、先に統合して最初からやり直す": tuple(
        (doc, heading, pattern)
        for doc, heading in (("aico-archive", "## 手順"), (SPEC_SKILLS, "#### `aico-archive`"))
        for pattern in (
            r"^ *2\. 未統合のブランチが、対象記録への参照を加えていないか、対象記録そのものを変えていないかを確かめる",
            r"見つかったブランチが統合済みであれば除く。.*`status`（`done` / `cancelled`）か、PR / MR 一覧で確かめる",
            r"未統合のブランチが参照を加えているか、対象記録を変えていれば、そのブランチを統合し、手順 ?1 ?からやり直す",
            r"作業中でまだ統合できない場合は、完了を待つか、先にアーカイブして後で直すかを、人間に確認する",
        )
    ),
    "アーカイブした後も、PR / MR を出す前に、最新の統合ブランチを取り込み、リンク切れがないことを確かめる（pr-only）": (
        *(
            (doc, heading, pattern)
            for doc, heading in (("aico-archive", "## 手順"), (SPEC_SKILLS, "#### `aico-archive`"))
            for pattern in (
                r"`pr-only` では、変更をコミットした後、PR / MR を出す前に、もう一度、最新の統合ブランチを管理用ブランチへ取り込み、`doctor\.py` で、リンク切れがないことを確かめる",
                r"PR / MR を出してから日が空いた場合は、統合する直前にも、同じことを行う",
            )
        ),
        (SPEC_BRANCHING, "#### 共有記録・管理作業", r"アーカイブでは、PR / MR を出す前に、もう一度、最新の統合ブランチを取り込み、リンク切れがないことを確かめる"),
    ),
    "先にアーカイブして切れたリンクは、リンク先を archived/ のパスにするか、../ を加えて直す。pr-only では、後から統合するブランチで直す": tuple(
        (doc, heading, pattern)
        for doc, heading in (("aico-archive", "## 手順"), (SPEC_SKILLS, "#### `aico-archive`"))
        for pattern in (
            r"対象記録へのリンク\*\*：リンク先を `archived/` のパスに直す",
            r"対象記録に書かれたリンク\*\*：記録が ?1 ?階層深くなったため、リンク先に `\.\./` を ?1 ?つ加える",
            r"`local-update` では、統合した後に、統合ブランチで直す。"
            r"`pr-only` では、後から統合するブランチ（参照を加えたブランチか、アーカイブした管理用ブランチ）に、最新の統合ブランチを取り込み、統合する前に、そのブランチで直す",
            r"統合した後に気づいた場合は、管理用ブランチで直す",
        )
    ),
    "作業ブランチを統合した後に、リンク切れがないことを確かめ、archived/ のパスに直す（local-update）": tuple(
        (doc, heading, r"`doctor\.py` で、リンク切れがないことを確かめる。.*リンク先を `archived/` のパスに直す")
        for doc, heading in (
            ("aico-ticket-close", "### 2. 統合ブランチ側（統合と一覧再生成、`local-update` のみ。手順 1 は `pr-only` でも行う）"),
            (SPEC_SKILLS, "#### `aico-ticket-close`"),
        )
    ),
    "PR / MR を出す前に、最新の統合ブランチを取り込み、リンク切れがないことを確かめる。統合した後に気づいたら、管理用ブランチで直す（pr-only）": (
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"\*\*`pr-only`\*\*：コミットした後、PR / MR を出す前に、最新の統合ブランチを作業ブランチへ取り込み、`doctor\.py` で、リンク切れがないことを確かめる"),
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"切れていれば、リンク先を `archived/` のパスに直してコミットする。統合した後に気づいた場合は、管理用ブランチで直す"),
        ("aico-ticket-cancel", "### 1. 中止確定", r"\*\*`pr-only`\*\*：PR / MR で統合する。\n(?: {5}- .*\n)* {5}- PR / MR を出す前に、.*最新の統合ブランチを取り込み、リンク切れがないことを確かめる"),
        (POLICY_BRANCHING, "#### PR 型（`pr-only`）", r"^\| \*\*管理用ブランチ\*\* \|[^|]*統合した後に見つかった、記録のリンク切れの修正"),
        (SPEC_BRANCHING, "### 2.2. PR 型（`pr-only`）", r"^\| \*\*管理用ブランチ\*\* \|[^|]*統合した後に見つかった、記録のリンク切れの修正"),
        (GUIDE_PR_ONLY, "### 統合ブランチでは何も変更しない", r"^\| \*\*管理用ブランチ\*\* \|[^|]*\|[^|]*統合後に見つかったリンク切れの修正"),
        (SPEC_BRANCHING, "#### 基本形（1 PR 完結）", r"PR / MR を出す前に、最新の統合ブランチを作業ブランチへ取り込み、`doctor\.py` で、リンク切れがないことを確かめる"),
        (SPEC_BRANCHING, "#### 基本形（1 PR 完結）", r"統合した後に気づいた場合は、管理用ブランチで直し"),
        (SPEC_BRANCHING, "#### 中止", r"PR / MR を出す前に、基本形の手順5と同じく、最新の統合ブランチを取り込み、リンク切れがないことを確かめる"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"`pr-only` では、コミットした後、PR / MR を出す前に、最新の統合ブランチを作業ブランチへ取り込み、`doctor\.py` で、リンク切れがないことを確かめる"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"PR / MR を出す前に、`aico-ticket-close` と同じく、最新の統合ブランチを取り込み、リンク切れがないことを確かめる"),
        (GUIDE_PR_ONLY, "### Step 3：完了を確定して PR / MR を出す", r"最新の統合ブランチを取り込んで確かめてから push し"),
        (GUIDE_PR_ONLY, "### Step 3：完了を確定して PR / MR を出す", r"git pull --ff-only\n[\s\S]*git merge main\n\n# リンク切れが表示されたら、push する前に直してコミットする\ntools/aico doctor\n\ngit push -u origin HEAD$"),
        (GUIDE_PR_ONLY, "### Step 3：完了を確定して PR / MR を出す", r"リンク先を `archived/` のパスに直してコミットします。統合した後に気づいた場合は、管理用ブランチで直します"),
        (GUIDE_PR_ONLY, "## 7. チケットを中止する", r"PR / MR を出す前に、4 章の Step 3 と同じく、最新の統合ブランチを取り込み"),
    ),
    "中止を統合ブランチへ反映した後に、リンク切れと、片側だけの相互参照がないことを確かめて直す（local-update）": tuple(
        (doc, heading, pattern)
        for doc, heading in (
            ("aico-ticket-cancel", "### 2. 統合ブランチ側（反映後の確認と一覧再生成、`local-update` のみ）"),
            (SPEC_SKILLS, "#### `aico-ticket-cancel`"),
        )
        for pattern in (
            r"`doctor\.py` で、リンク切れと、片側だけの相互参照がないことを確かめる",
            r"リンク切れ\*\*：.*リンク先を `archived/` のパスに直す",
            r"片側だけの相互参照\*\*：記録のみ取り込んだときに、.*消えた ?ID ?を、`update_frontmatter\.py` の `--add`（`parent` は `--set`）で加え直す",
        )
    ),
    "中止を統合ブランチへ反映するときの競合は、完了を統合するときと同じ方法で解消する（local-update）": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"\*\*`local-update`\*\*：.*競合した場合は、`aico-ticket-close` の「2\. 統合ブランチ側」の手順 1 のとおり解消する"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"競合した場合は、`04`章3\.1節に従って解消する"),
    ),
    "手順書を改訂したときは、本文を直した後に、updated を現在日時にする": tuple(
        (doc, heading, r"改訂時は、本文を直した後に、`update_frontmatter\.py[^`]*` で `updated` を現在日時にする")
        for doc, heading in (("aico-create-runbook", "## 手順"), (SPEC_SKILLS, "#### `aico-create-runbook`"))
    ),
    "完了後の修正では、承認を得て完了を取り消し、確定し直す": (
        ("aico-ticket-close", "### 4. 完了後に PR / MR で修正を求められた場合", r"人間の承認を得て、`closing / working` へ戻し"),
        ("aico-ticket-close", "### 4. 完了後に PR / MR で修正を求められた場合", r"人間の承認を得て完了を確定し直す（`local-update` では、PR / MR 統合後に「2\. 統合ブランチ側」へ進む）"),
        (SPEC_BRANCHING, "### 3.4. 完了後に PR / MR で修正を求められた場合（両方の統合ポリシーに共通）", r"人間の承認を得て、`update_frontmatter\.py --force` で"),
        (SPEC_BRANCHING, "### 3.4. 完了後に PR / MR で修正を求められた場合（両方の統合ポリシーに共通）", r"人間の承認を得て完了を確定し直す（`03`章1\.3節）。`local-update` では、PR / MR で統合した後に第3\.1節の手順4（一覧再生成）へ進む"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"完了後に PR / MR で修正を求められた場合（`pr-only` および `local-update` の統合前）：`status: done` から開始する"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"完了後に PR / MR で修正を求められた場合（`04`章3\.4節）も同じとする（`local-update` では統合後に手順2へ進む）"),
        (GUIDE_PR_ONLY, "### PR / MR で修正を求められたとき", r"完了をいったん取り消し、指摘を記録して直します"),
        (GUIDE_COMMON, "### Q11：完了を確定して PR / MR を出した後に、修正を求められた場合はどうすればよいですか？", r"完了をいったん取り消し、修正・再確認・完了の確定し直しを行ってください。直接コミット型では、PR / MR が統合された後に統合ブランチ側で一覧を再生成します"),
    ),
    "完了を取り消して直すのは、PR / MR が統合される前だけとし、統合した後の問題は新しいチケットで直す": (
        ("aico-ticket-close", "### 4. 完了後に PR / MR で修正を求められた場合", r"PR / MR が統合される前の修正だけを対象とする（`pr-only` に加え、`local-update` で作業ブランチを PR / MR 統合する場合の統合前修正にも適用する）。統合された後に見つかった問題は、完了を取り消さず、新しいチケットで直す"),
        (SPEC_BRANCHING, "### 3.4. 完了後に PR / MR で修正を求められた場合（両方の統合ポリシーに共通）", r"PR / MR が統合される前の修正だけを対象とする（`pr-only` に加え、`local-update` で作業ブランチを PR / MR 統合する場合の統合前修正にも適用する）。統合された後に見つかった問題は、完了を取り消さず、新しいチケットで直す"),
        (GUIDE_PR_ONLY, "### PR / MR で修正を求められたとき", r"PR / MR が統合される前に指摘を受けた場合は"),
        (GUIDE_PR_ONLY, "### PR / MR で修正を求められたとき", r"^PR / MR が統合された後に見つかった問題は、完了を取り消さず、新しいチケットで直します"),
        (GUIDE_COMMON, "### Q11：完了を確定して PR / MR を出した後に、修正を求められた場合はどうすればよいですか？", r"PR / MR が統合される前であれば、直接コミット型（`local-update`）・PR 型（`pr-only`）のどちらでも同じ手順で修正できます（統合された後に見つかった問題は、完了を取り消さず新しいチケットで直します）"),
    ),
    "PR / MR の文面は、比較先ブランチから分岐した後の差分で作る": (
        ("aico-ticket-pr", "## 手順", r"比較先ブランチから分岐した後の変更ファイル（`git diff --name-status <比較先ブランチ>\.\.\.HEAD`"),
        (SPEC_SKILLS, "#### `aico-ticket-pr`", r"比較先ブランチから分岐した後の `git diff <比較先ブランチ>\.\.\.HEAD`"),
    ),
    "着手済みのチケットを中止するときは、統合の前に、変更ファイルを残した成果物に合わせる（pr-only）": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"\*\*`pr-only`\*\*：PR / MR で統合する。\n(?: {5}- .*\n)* {5}- 着手済みの場合は、成果物を残すかどうかにかかわらず、統合する前に、ローカルの統合ブランチを最新にし、`update_changed_files\.py` で"),
        (SPEC_BRANCHING, "#### 中止", r"成果物を残すかどうかにかかわらず、統合する前に、ローカルの統合ブランチを最新にして `## 変更ファイル` を更新し"),
        (GUIDE_PR_ONLY, "## 7. チケットを中止する", r"成果物を残すかどうかにかかわらず、統合する前に、変更ファイルの一覧も更新します"),
    ),
    "着手済みのチケットを成果物を残さずに中止するときは、成果物の変更を取り消し、記録だけを統合する（pr-only）": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"成果物の変更を取り消してから、記録だけを統合する"),
        (SPEC_BRANCHING, "#### 中止", r"成果物の変更を取り消してから、記録だけを統合する"),
        (GUIDE_PR_ONLY, "## 7. チケットを中止する", r"成果物の変更を取り消してから、チケットの記録だけを統合します"),
    ),
    "残さない成果物へのリンクは外し、残さなかったことがわかる記述にする（両方の統合ポリシー）": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"記録だけを統合する。残さない成果物へのリンクは外し、残さなかったことがわかる記述にする"),
        ("aico-ticket-cancel", "### 2. 統合ブランチ側（反映後の確認と一覧再生成、`local-update` のみ）", r"残さない成果物へのリンク切れ\*\*：.*リンクを外し、残さなかったことがわかる記述にする"),
        (SPEC_BRANCHING, "#### 中止", r"記録だけを統合する。残さない成果物へのリンクは外し、残さなかったことがわかる記述にする"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"`pr-only`：.*残さない成果物へのリンクは外し、残さなかったことがわかる記述にする"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"残さない成果物へのリンク切れ\*\*：.*リンクを外し、残さなかったことがわかる記述にする"),
    ),
    "未統合の起票を破棄するときは、実施記録に加わった followups も元に戻す": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"`followups`.*起票前の内容に戻す"),
        (SPEC_BRANCHING, "#### 中止", r"`followups` の変更も元に戻す"),
        (GUIDE_PR_ONLY, "## 7. チケットを中止する", r"`followups`）も元に戻します"),
    ),
    "pr-only では、統合後に一覧を再生成しない": (
        ("aico-ticket-status", "## 手順", r"`pr-only` では、PR / MR の統合待ち（統合後の一覧再生成は不要）"),
        (SPEC_BRANCHING, "#### 基本形（1 PR 完結）", r"マージ後の一覧再生成は不要である"),
        (GUIDE_PR_ONLY, "### Step 3：完了を確定して PR / MR を出す", r"統合後に一覧を再生成する必要はありません"),
        (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"一覧の再生成は不要です"),
    ),
    "local-update で PR / MR 統合後に一覧を再生成するときは、先にローカルの統合ブランチを git pull --ff-only で最新にし、コミット後に push を案内する": (
        ("aico-ticket-close", "### 2. 統合ブランチ側（統合と一覧再生成、`local-update` のみ。手順 1 は `pr-only` でも行う）", r"PR / MR で統合した後は、先に、ローカルの統合ブランチを `git pull --ff-only` で最新にしてから実行する"),
        ("aico-ticket-close", "### 2. 統合ブランチ側（統合と一覧再生成、`local-update` のみ。手順 1 は `pr-only` でも行う）", r"まとめてコミットし、リモート運用時は push を案内する"),
        (SPEC_BRANCHING, "### 3.1. 直接コミット型（`local-update`）", r"PR / MR で統合した後は、ローカルの統合ブランチを `git pull --ff-only` で最新にしてから再生成し、リモートがある場合はコミット後に push を案内する"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"PR / MR で統合した後は、先にローカルの統合ブランチを `git pull --ff-only` で最新にする"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"一覧の再生成とリンクの修正を、まとめてコミットし、リモート運用時は push を案内する"),
        (GUIDE_TUTORIAL, "## Step 7：クローズして統合ブランチへ取り込む", r"PR / MR で統合した場合は、先に統合ブランチを `git pull --ff-only` で最新にしてから一覧更新を行い、コミット後に必要なら push してください"),
        (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"PR / MR で取り込んだ場合は、先に `git pull --ff-only` で手元の統合ブランチを最新にしてから実行し、コミット後に必要に応じて push してください"),
    ),
    "途中で区切って閉じるとき、既存の起票済みチケットへ引き継ぐ場合は新規起票を省略し、本チケット側へリンクだけを記録する（作業ブランチ上で引き継ぎ先を編集しない）": (
        ("aico-ticket-close", "### 3. 途中で区切って閉じる場合", r"既存の起票済みチケットへ引き継ぐ場合（両方の統合ポリシーに共通）\*\*：新規起票は省略し、本チケット側へ引き継ぎ先のリンクだけを記録する（作業ブランチ上で引き継ぎ先チケットの記録は編集しない）"),
        (SPEC_BRANCHING, "### 3.3. 途中で区切って閉じる場合（両方の統合ポリシーに共通）", r"既存の起票済みチケットへ引き継ぐ場合（両方の統合ポリシーに共通）\*\*：新規起票は省略し、本チケット側へ引き継ぎ先のリンクだけを記録する（作業ブランチ上で引き継ぎ先チケットの記録は編集しない）"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"既存の起票済みチケットへ引き継ぐ場合は新規起票を省略し本チケット側へリンクのみ記録する"),
        (GUIDE_COMMON, "### 手順", r"すでに起票済みのチケットへ引き継ぐ場合は新規起票を省略し、本チケット側へリンクだけを記録します（作業ブランチ上で引き継ぎ先チケットの記録は編集しません）"),
    ),
    "local-update で未着手かつ統合ブランチへ未コミットの起票のみ、人間合意で記録を残さず破棄してよく、コミット済みの起票は status: cancelled を残す": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"`local-update` で未着手かつ統合ブランチへ未コミットの起票\*\*：人間が合意すれば、中止を記録せずに破棄してよい（統合ブランチへすでにコミット済みの起票は、`status: cancelled` で中止記録を残す）"),
        (SPEC_BRANCHING, "### 3.1. 直接コミット型（`local-update`）", r"未着手かつ統合ブランチへ未コミットの起票のみ、人間合意のうえ記録を残さず破棄してよい。コミット済みの起票は `status: cancelled` を残す"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"未着手かつ統合ブランチへ未コミットの起票のみ、人間が合意すれば中止を記録せずに破棄してよい.*コミット済み起票は `status: cancelled` を残す"),
    ),
    "中止するとき、未達成の AC と plan.md の未完了ステップは [ ] のまま残す": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"未達成の AC と `plan\.md` の未完了ステップは `\[x\]` を付けず `\[ \]` のまま残す"),
        (SPEC_BRANCHING, "#### 中止", r"未達成のACと `plan\.md` の未完了ステップは `\[ \]` のまま残す"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"未達成 AC と `plan\.md` 未完了ステップは `\[ \]` のまま残す"),
        (GUIDE_PR_ONLY, "## 7. チケットを中止する", r"未達成の AC や `plan\.md` の未完了ステップは `\[ \]` のまま残し"),
    ),
    "pr-only で成果物を残さずに中止するときは、git merge-base で分岐点を調べ、変更ファイルは git checkout で戻し、新規は git rm、リネームは旧パス復元＋新パス git rm する": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"`git merge-base <統合ブランチ> HEAD` で分岐点を調べ、変更した既存ファイルは `git checkout <分岐点> -- <パス>` で戻し、新規成果物は `git rm <パス>` で削除する（リネーム時は旧パスを `git checkout <分岐点> -- <旧パス>` で復元して新パスを `git rm <新パス>` で削除する"),
        (SPEC_BRANCHING, "#### 中止", r"`git merge-base <統合ブランチ> HEAD` で分岐点を調べ、変更した既存ファイルは `git checkout <分岐点> -- <パス>` で戻し、新規成果物は `git rm <パス>` で削除する（リネーム時は旧パスを `git checkout <分岐点> -- <旧パス>` で復元して新パスを `git rm <新パス>` で削除する"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"`git merge-base <統合ブランチ> HEAD` で分岐点を調べ、変更した既存ファイルは `git checkout <分岐点> -- <パス>` で戻し、新規成果物は `git rm <パス>` で削除する（リネーム時は旧パス復元＋新パス `git rm`"),
        (GUIDE_PR_ONLY, "## 7. チケットを中止する", r"`git merge-base main HEAD` で分岐点を調べて `git checkout <分岐点> -- <パス>`（新規作成は `git rm <パス>`、リネームは旧パス復元＋新パス `git rm`）で戻します"),
    ),
    "local-update で記録のみ取り込んで中止するときは、作業ブランチで中止記録をコミット後に統合ブランチへ切り替え、git checkout <作業ブランチ> で記録だけを取り込んでコミットする": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"記録のみ取り込む場合は、作業ブランチで中止記録をコミットした後に統合ブランチへ切り替え、`git checkout <作業ブランチ> -- <管理ルート>/04\.tickets/<チケットID>` で記録だけを取り込んでコミットする"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"記録のみ取り込む場合は作業ブランチで中止記録コミット後に統合ブランチへ切り替え `git checkout <作業ブランチ> -- <管理ルート>/04\.tickets/<チケットID>` で取り込んでコミットする"),
    ),
    "local-update で成果物を残さず記録のみ取り込んでコミットした場合は、一覧再生成の前にクリーンな作業ツリー（または --committed-only）で update_changed_files.py --ticket を実行し、残さなかった成果物を ## 変更ファイル から除く": (
        ("aico-ticket-cancel", "### 2. 統合ブランチ側（反映後の確認と一覧再生成、`local-update` のみ）", r"成果物を残さず記録のみ取り込んでコミットした場合のみ）\*\*：`doctor\.py` の検出有無にかかわらず、取り込みをコミットした後、手順 2 の前に、他作業の未コミット変更・未追跡ファイルがないクリーンな作業ツリー（または `--committed-only` 指定）で `update_changed_files\.py --ticket <チケットID> --json` を実行し、残さなかった成果物を `## 変更ファイル` から除く"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"成果物を残さず記録のみ取り込んでコミットした場合は、`doctor\.py` の検出有無にかかわらず、一覧再生成の前に、他作業の未コミット変更・未追跡ファイルがないクリーンな作業ツリー（または `--committed-only` 指定）で `update_changed_files\.py --ticket <チケットID> --json` を実行し、`## 変更ファイル` から残さなかった成果物を除く"),
        (SPEC_SCRIPTS, "### 4.3. 状態・記録・一覧更新スクリプト", r"`local-update` の `aico-ticket-cancel` で成果物を残さず記録のみを統合ブランチへ取り込んでコミットした後にも、他作業の未コミット変更・未追跡ファイルがないクリーンな作業ツリー（または `--committed-only` 指定）で `--ticket <チケットID>` を指定して実行し、残さなかった成果物を `## 変更ファイル` から除く"),
    ),
    "pr-only で既存の管理用ブランチから始める場合は、PR / MR 一覧や最新化した統合ブランチの記録で統合済みでないことを確かめ、統合済みなら使い回さず作り直す": (
        ("aico-discuss", "## 前提条件", r"`pr-only` では、現在の管理用ブランチが統合済みでないことを PR / MR 一覧や最新化した統合ブランチの記録で確かめる（統合済みなら使い回さず、最新の統合ブランチから作り直す）"),
        (SPEC_BRANCHING, "#### 共有記録・管理作業", r"管理用ブランチは使い回さず、既存の管理用ブランチ上で始める場合も PR / MR 一覧や最新化した統合ブランチの記録で統合済みでないことを確かめ、統合済みなら最新の統合ブランチから作り直す"),
        (SPEC_SKILLS, "#### `aico-discuss`", r"`pr-only` では、現在の管理用ブランチが統合済みでないことを PR / MR 一覧や最新化した統合ブランチの記録で確認し、統合済みなら使い回さず作り直す"),
        (GUIDE_PR_ONLY, "### 議事録・ADR・Runbook は管理用ブランチで作る", r"既存の管理用ブランチで始める場合は、PR / MR の一覧や最新化した統合ブランチの記録で統合済みでないことを確かめ、統合済みなら使い回さず最新の統合ブランチから作り直します"),
    ),
    "pr-only で統合済みのチケットや ADR について後から議事録を作る場合は、既存記録を変えず議事録側へ --add tickets= / --add adrs= と本文リンクを記録する": (
        ("aico-discuss", "## 手順", r"統合済みのチケットや ADR について後から議事録を作る場合は、既存のチケット・ADR は変更せず、議事録側へ `update_frontmatter\.py --file <議事録のパス> --add tickets=<チケットID> --json`（ADR は `--add adrs=<ADR_ID>`）と本文の相対リンクを記録する"),
        (SPEC_SKILLS, "#### `aico-discuss`", r"統合済みのチケットや ADR について後から議事録を作る場合は既存記録を変更せず議事録側へ `--add tickets=<ID>` / `--add adrs=<ID>` と本文リンクを記録する"),
        (GUIDE_PR_ONLY, "### 未統合の記録を参照する場合は、同じブランチで作る", r"統合済みのチケットや ADR について後から議事録を作る場合も、既存のチケット・ADR は変更せず、議事録側へ `tools/aico update_frontmatter --file management/02\.discussions/<議事録>\.md --add tickets=<チケットID>`（ADR は `--add adrs=<ADR_ID>`）と本文の相対リンクを記録します"),
    ),
    "完了後に統合前の PR / MR で修正を求められた場合は、aico-ticket-status からも aico-ticket-close の修正対応手順へ進むよう案内する": (
        ("aico-ticket-status", "## 手順", r"完了後に統合前の PR / MR で修正を求められた場合は、`aico-ticket-close` の「4\. 完了後に PR / MR で修正を求められた場合」へ進む"),
        (SPEC_SKILLS, "### 2.2. `aico-ticket-status` による推奨次スキルの決定表", r"完了後に統合前の PR / MR で修正を求められた場合は、`aico-ticket-close` の修正対応手順［`04`章3\.4節］へ進む"),
        (GUIDE_PR_ONLY, "### PR / MR で修正を求められたとき", r"`/aico-ticket-status` からも、統合前 PR / MR で修正を求められた場合はこの手順へ進むよう案内されます"),
    ),
    "実装途中のコミットは必須とせず、検証後にコミットする場合は検証を終えてから人間の了承を得て行い、別作業へ移る場合は AGENTS.md に従う": (
        ("aico-ticket-implement", "## 手順", r"途中でのコミットは必須とせず、クロージングでまとめてコミットしてよい。区切りのよい検証後にコミットする場合は検証を終えてから人間の了承を得て行い、別作業へ移る場合は `AGENTS\.md` に従う（検証途中でも人間の了承を得てコミット可）"),
        (SPEC_SKILLS, "#### `aico-ticket-implement`", r"途中でのコミットは必須とせず、クロージングでまとめてコミットしてよい。区切りのよい検証後にコミットする場合は検証を終えてから人間の了承を得て行い、別作業へ移る場合は `AGENTS\.md` に従う（検証途中でも人間の了承を得てコミット可）"),
    ),
    "作業ブランチに作成済みの ADR を後から管理用ブランチへ移して先行統合する場合は、一時コミット／退避・未マージ参照除去・--supersedes 再実行・作業ブランチ側 ADR 除去を経て取り込む（pr-only）": (
        ("aico-create-adr", "### 作業中の ADR を先に統合する場合（`pr-only`）", r"その ADR も含めて作業ブランチへ一時コミット（または作業ツリー外へ退避）してから切り替える"),
        ("aico-create-adr", "### 作業中の ADR を先に統合する場合（`pr-only`）", r"`git checkout <作業ブランチ> -- <ADRパス>`（または退避ファイル）で配置し、frontmatter の `tickets` に加えて本文 `## 関連` にある未マージのチケット・議事録・同ブランチ作成の別 ADR への相対リンクを除去する。作業ブランチで `--supersedes` を実行済みだった場合は、管理用ブランチ側で `update_frontmatter\.py` の `--supersedes` をやり直す"),
        ("aico-create-adr", "### 作業中の ADR を先に統合する場合（`pr-only`）", r"作業ブランチ上の ADR 本体（追跡済みなら `git rm`、未追跡なら削除）、旧 ADR への `--supersedes` 変更、および `index\.md`・`plan\.md`・`notes/` に書かれた未統合 ADR への参照を除去してコミットする"),
        (SPEC_BRANCHING, "#### 共有記録・管理作業", r"その ADR も含めて作業ブランチへ一時コミット（または作業ツリー外へ退避）してから切り替える"),
        (SPEC_BRANCHING, "#### 共有記録・管理作業", r"`git checkout <作業ブランチ> -- <ADRパス>`（または退避ファイル）で配置し、frontmatter の `tickets` に加えて本文 `## 関連` にある未マージのチケット・議事録・同ブランチ作成の別 ADR への相対リンクを除去する。作業ブランチで `--supersedes` を実行済みだった場合は、管理用ブランチ側で `update_frontmatter\.py` の `--supersedes` をやり直す"),
        (SPEC_BRANCHING, "#### 共有記録・管理作業", r"作業ブランチ上の ADR 本体（追跡済みなら `git rm`、未追跡なら削除）、旧 ADR への `--supersedes` 変更、および `index\.md`・`plan\.md`・`notes/` に書かれた未統合 ADR への参照を除去してコミットする"),
        (SPEC_SKILLS, "#### `aico-create-adr`", r"`plan\.md` への後追いステップ追記と一時コミット［または退避］のうえ管理用ブランチへ `git checkout`［または配置］し、未マージの `tickets`・本文相対リンク除去、必要時の `--supersedes` 再実行、および管理用ブランチでの `doctor\.py` 確認を経て統合し、作業ブランチ側の ADR 本体・旧 ADR への `--supersedes` 変更戻し・参照除去を行ってから取り込む"),
        (GUIDE_PR_ONLY, "### 作業中の ADR を先に統合する", r"`plan\.md` へ後追い用の未完了ステップ.*一時コミット（または退避）します"),
        (GUIDE_PR_ONLY, "### 作業中の ADR を先に統合する", r"`git checkout <作業ブランチ> -- <ADRパス>`（または退避ファイル）で配置し、frontmatter の `tickets` と本文にある未マージのチケット・議事録・同ブランチ作成の別 ADR への相対リンクを取り除き、旧 ADR を置換する場合は管理用ブランチ側で `--supersedes` をやり直します"),
        (GUIDE_PR_ONLY, "### 作業中の ADR を先に統合する", r"作業ブランチ上の ADR 本体削除・旧 ADR 変更戻し・`index\.md`／`plan\.md`／`notes/` からの未統合 ADR 参照除去を済ませてコミットします"),
    ),
    "統合ブランチとの差分は、分岐した後の差分（git diff <統合ブランチ>...HEAD と未コミット差分）で確認する": (
        ("aico-ticket-status", "## 手順", r"統合ブランチから分岐した後の差分（`git diff <統合ブランチ>\.\.\.HEAD`、未コミット差分も含む）"),
        ("aico-review", "## 入力", r"統合ブランチから分岐した後の差分（`git diff <統合ブランチ>\.\.\.HEAD` および未コミット差分"),
        (SPEC_WORKFLOW, "### 3.2. セッションリセットと再開時の実物照合手順", r"統合ブランチから分岐した後の `git diff <統合ブランチ>\.\.\.HEAD`（未コミット差分を含む"),
        (SPEC_SKILLS, "#### `aico-ticket-status`", r"統合ブランチから分岐した後の `git diff <統合ブランチ>\.\.\.HEAD`（未コミット差分も含む）"),
        (SPEC_SKILLS, "#### `aico-review`", r"統合ブランチから分岐した後の差分（`git diff <統合ブランチ>\.\.\.HEAD` および未コミット差分）"),
    ),
    "統合完了後のローカルブランチ削除は導入先の運用に委ね、任意で削除する場合は merge なら -d、squash / rebase なら統合完了を確認したうえで -D を使う": (
        ("aico-ticket-close", "## 報告形式", r"導入先の運用に委ねる（人間の判断で削除する場合の例：merge 統合は `git branch -d <作業ブランチ>`、squash / rebase 統合は統合完了を確認したうえで `git branch -D <作業ブランチ>`）"),
        ("aico-ticket-cancel", "## 報告形式", r"導入先の運用に委ねる（人間の判断で削除する場合の例：merge 統合は `git branch -d <ブランチ>`、squash / rebase 統合は統合完了を確認したうえで `git branch -D <ブランチ>`）"),
        (SPEC_BRANCHING, "### 3.1. 直接コミット型（`local-update`）", r"導入先プロジェクトの運用に従う（人間の判断で削除する場合の例：merge 統合は `git branch -d <ブランチ>`、squash / rebase 統合は統合完了を確認したうえで `git branch -D <ブランチ>`）"),
        (SPEC_BRANCHING, "#### 基本形（1 PR 完結）", r"統合後のローカルブランチ削除は導入先プロジェクトの運用に従う（任意削除の例は第3\.1節の手順4と同じ）"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"統合完了後のブランチ削除は導入先の運用に委ねる（任意削除例は `04`章3\.1節・3\.2節）"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"統合完了後のブランチ削除は導入先の運用に委ねる（任意削除例は `04`章3\.1節・3\.2節）"),
        (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"導入先の運用に任せますが、削除する場合は merge 統合なら `git branch -d <ブランチ名>`、squash / rebase 統合では `-d` が通らないことがあるため統合完了を確認したうえで `git branch -D <ブランチ名>` を使います"),
        (GUIDE_PR_ONLY, "### Step 3：完了を確定して PR / MR を出す", r"導入先の運用に任せますが、削除する場合は merge 統合なら `git branch -d <ブランチ名>`、squash / rebase 統合では `-d` が通らないことがあるため統合完了を確認したうえで `git branch -D <ブランチ名>` を使います"),
    ),
    "アーカイブ実行後は doctor.py で確認したうえで変更をコミットする（local-update は統合ブランチでコミット・必要に応じ push、pr-only は管理用ブランチでコミットし取り込み確認後に PR / MR で統合）": (
        ("aico-archive", "## 手順", r"`local-update` では、確認後に変更を統合ブランチへコミットし、必要に応じて push する"),
        ("aico-archive", "## 手順", r"問題がなければ PR / MR で統合する"),
        (SPEC_SKILLS, "#### `aico-archive`", r"`local-update` では、`doctor\.py` でリンク切れがないことを確認した後に統合ブランチへコミットし、必要に応じて push する"),
        (SPEC_SKILLS, "#### `aico-archive`", r"問題がなければ PR / MR で統合する"),
        (GUIDE_PR_ONLY, "### 議事録・ADR・Runbook は管理用ブランチで作る", r"`/aico-archive` は、管理用ブランチで実行し、PR / MR で統合します"),
    ),
    "local-update で議事録を既存のチケット・ADR へ後から関連付ける場合は、update_frontmatter.py --file <議事録のパス> --add tickets= / adrs= を実行し、自動書き戻し・updated の扱い・本文手動追記・競合時対処を踏まえて進める": (
        ("aico-discuss", "## 手順", r"既存のチケットや ADR へ後から関連付ける場合は、次のコマンドのように議事録側へ `--add tickets=<チケットID>`（ADR は `--add adrs=<ADR_ID>`）を実行すると、スクリプトが相手側にも自動書き戻しする（チケットの `updated` は不変、ADR の `updated` は更新される）。本文の相対リンクは双方へ手動で追記する。作業中のチケットへ関連付けた後に作業ブランチの統合で競合した場合は、`aico-ticket-close` の手順で解消する"),
        (SPEC_SKILLS, "#### `aico-discuss`", r"`local-update` で既存のチケットや ADR へ後から関連付ける場合は、議事録側へ `update_frontmatter\.py --file <議事録のパス> --add tickets=<チケットID> --json`（ADR は `--add adrs=<ADR_ID>`）を実行し、スクリプトが相手側にも自動書き戻しする（チケットの `updated` は不変、ADR は更新、本文リンクは手動追記、作業中チケットとの競合時は `aico-ticket-close` 参照）"),
    ),
    "local-update で未 push コミットがある場合は、git log でリモートだけにあるコミットを確認する": (
        (AGENTS_MD, "## 1. 基本原則とガードレール", r"^    - \*\*`local-update`\*\*：`git log <統合ブランチ>\.\.origin/<統合ブランチ>` で確かめ、"),
        (SPEC_BRANCHING, "## 3. 起票から統合までの手順", r"^- \*\*`local-update`\*\*：`git log <統合ブランチ>\.\.origin/<統合ブランチ>` で確かめ、"),
        (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"\*\*直接コミット型\*\*：.*`git log main\.\.origin/main` でリモートだけにあるコミットがないか確かめ"),
    ),
    "アーカイブ後に別ブランチが元フォルダへ新下位フォルダのファイルを加えて残った場合は、種別ごとの移動先へ移し、管理対象 .md の ../ 補正と空フォルダ削除を行う": (
        ("aico-archive", "## 手順", r"別のブランチが元フォルダに新しい下位フォルダ（`artifacts/` や `notes/` 等）のファイルを加えていた場合\*\*：Git は競合として検出せず、`doctor\.py` も取り残しを示さない場合があるため、未統合のブランチを確認するときやマージ直後に元の場所にフォルダが残っていないかを確認する"),
        ("aico-archive", "## 手順", r"対象の中身を次の移動先へ移し（管理対象の `.md`［`notes/` 等］に含まれる、対象記録の外を指す相対リンクにのみリンク先へ `\.\./` を 1 つ加えて補正し、同一記録内を指すリンクは変更しない）、空になった元フォルダを削除する"),
        ("aico-archive", "## 手順", r"02\.discussions/archived/<議事録>\.md[\s\S]*03\.adr/archived/<ADR>\.md[\s\S]*04\.tickets/archived/<チケットID>/[\s\S]*05\.runbooks/archived/<runbook>/[\s\S]*05\.runbooks/<runbook>/records/archived/<実施記録>/"),
        (SPEC_SKILLS, "#### `aico-archive`", r"別のブランチが元フォルダに新しい下位フォルダ（`artifacts/` や `notes/` 等）のファイルを加えていた場合\*\*：Git は競合として検出せず、`doctor\.py` も取り残しを示さない場合があるため、未統合ブランチ確認時やマージ直後に元フォルダが残存していないかを確認する"),
        (SPEC_SKILLS, "#### `aico-archive`", r"02\.discussions/archived/<議事録>\.md.*03\.adr/archived/<ADR>\.md.*04\.tickets/archived/<チケットID>/.*05\.runbooks/archived/<runbook>/.*05\.runbooks/<runbook>/records/archived/<実施記録>/.*管理対象 `.md` の移動時は、対象記録の外を指す相対リンクにのみリンク先へ `\.\./` を1つ加えて補正し、同一記録内を指すリンクは変更しない）、空になった元フォルダを削除する"),
    ),
    "pr-only で中止するときは、取り込む前に中止記録と変更ファイルの更新をコミットし、記録本文が競合した場合は統合ブランチ側の archived/ 反映と作業ブランチ側の中止記述の両方を残して解消する": (
        ("aico-ticket-cancel", "### 1. 中止確定", r"取り込む前に中止記録と `## 変更ファイル` の更新をコミットしておく"),
        ("aico-ticket-cancel", "### 1. 中止確定", r"記録の本文（`## 親子チケット・関連` 等）が競合した場合は、統合ブランチ側の `archived/` 反映と作業ブランチ側の中止記述の両方を残して解消する"),
        (SPEC_BRANCHING, "#### 中止", r"取り込む前に中止記録と `## 変更ファイル` の更新をコミットしておく"),
        (SPEC_BRANCHING, "#### 中止", r"記録の本文（`## 親子チケット・関連` 等）が競合した場合は、統合ブランチ側の `archived/` 反映と作業ブランチ側の中止記述の両方を残して解消する"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"取り込む前に中止記録と変更ファイルの更新をコミットしておく"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"記録本文（`## 親子チケット・関連` 等）が競合した場合は、統合ブランチ側の `archived/` 反映と作業ブランチ側の中止記述の両方を残して解消する"),
    ),
    "統合前の未統合ブランチ上のチケット自体が完了済み（done / cancelled）か作業中かを確かめる場合は、git show <ブランチ>:<管理ルート>/04.tickets/<チケットID>/index.md で確認する": (
        ("aico-archive", "## 手順", r"統合前であり、そのブランチ上のチケット自体が完了済み（`done` / `cancelled`）か作業中かを確かめる場合は、`git show <ブランチ>:<管理ルート>/04\.tickets/<チケットID>/index\.md`（または対象記録の `index\.md`）で確認する"),
        (SPEC_SKILLS, "#### `aico-archive`", r"統合前であり、そのブランチ上のチケット自体が完了済み（`done` / `cancelled`）か作業中かを確かめる場合は、`git show <ブランチ>:<管理ルート>/04\.tickets/<チケットID>/index\.md` 等で確認する"),
    ),
    "リンク切れの手動修正では archive_record.py と同様に updated を変更しない": (
        ("aico-archive", "## 手順", r"リンク切れの手動修正では `archive_record\.py` と同様に `updated` を変更しない"),
        ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"リンク切れの手動修正では `archive_record\.py` と同様に `updated` を変更しない"),
        ("aico-ticket-close", "### 2. 統合ブランチ側（統合と一覧再生成、`local-update` のみ。手順 1 は `pr-only` でも行う）", r"リンク切れの手動修正では `archive_record\.py` と同様に `updated` を変更しない"),
        ("aico-ticket-cancel", "### 2. 統合ブランチ側（反映後の確認と一覧再生成、`local-update` のみ）", r"リンク切れの手動修正では `archive_record\.py` と同様に `updated` を変更しない"),
        (SPEC_SKILLS, "#### `aico-archive`", r"リンク切れの手動修正では `archive_record\.py` と同様に `updated` を変更しない"),
        (SPEC_SKILLS, "#### `aico-ticket-close`", r"リンク切れの手動修正では `archive_record\.py` と同様に `updated` を変更しない"),
        (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"リンク切れの手動修正では `archive_record\.py` と同様に `updated` を変更しない"),
    ),
    "local-update で統合ブランチ上から照会した際に古い記録から open（aico-ticket-start）と出た場合は、作業ブランチの実態を確認してマージ・一覧再生成や作業ブランチ再開へ読み替える": (
        ("aico-ticket-status", "## 手順", r"`local-update` で統合ブランチ上から照会した際に `open`（`aico-ticket-start`）と出たチケット\*\*：.*`git show <作業ブランチ>:<管理ルート>/04\.tickets/<チケットID>/index\.md` 等.*`status` が `done` / `cancelled` なら統合ブランチへのマージおよび一覧再生成、`in-progress` なら作業ブランチでの再開へ読み替える"),
        (SPEC_SKILLS, "### 2.2. `aico-ticket-status` による推奨次スキルの決定表", r"`local-update` で統合ブランチ上から照会した際に `open`（`aico-ticket-start`）と出たチケット\*\*：.*`git show <作業ブランチ>:<管理ルート>/04\.tickets/<チケットID>/index\.md` 等.*`done` / `cancelled` なら統合ブランチへのマージおよび一覧再生成、`in-progress` なら作業ブランチでの再開へ読み替える"),
        (GUIDE_COMMON, "### Q5：途中で別セッションや別ツールへ切り替えたいときは？", r"直接コミット型では、作業ブランチで進行・完了したチケットを統合ブランチから照会すると古い記録から未着手と表示されることがあるため、対応する作業ブランチの実態を確認してください"),
    ),
}
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s")
FENCE_LINE_RE = re.compile(r"^\s*(?:`{3,}|~{3,})")


def _distributed_skills() -> dict[str, Path]:
    """配布スキル 21 件の {スキル名: 本文のパス}。"""
    skills = {p.parent.name: p for p in CORE_SKILLS_DIR.glob("*/SKILL.md")}
    skills.update({p.stem: p for p in OPTIONAL_SKILLS_DIR.glob("*.md")})
    skills.update({p.parent.name: p for p in OPTIONAL_SKILLS_DIR.glob("*/SKILL.md")})
    return dict(sorted(skills.items()))


def _iter_lines_with_context(text: str) -> Iterator[tuple[int, str, str]]:
    """(行番号, 行, その行に掛かる文脈) を返す。

    文脈は、行自身・箇条書きの親項目・表の見出し行・小見出し（`###` 以下）をつないだ文字列とする。
    """
    headings: dict[int, str] = {}
    items: list[tuple[int, str]] = []
    table_header = ""
    in_fence = False
    for no, line in enumerate(text.splitlines(), 1):
        is_fence_line = bool(FENCE_LINE_RE.match(line))
        in_code = in_fence or is_fence_line
        if is_fence_line:
            in_fence = not in_fence
        heading = None if in_code else re.match(r"^(#+)\s", line)
        if heading:
            level = len(heading.group(1))
            headings = {lv: h for lv, h in headings.items() if lv < level}
            headings[level] = line
            items = []
        elif line.strip():
            indent = len(line) - len(line.lstrip())
            items = [(i, t) for i, t in items if i < indent]
        if in_code or not line.lstrip().startswith("|"):
            table_header = ""
        elif not table_header:
            table_header = line
        yield no, line, "\n".join(
            [line, table_header, *(t for _, t in items), *(h for lv, h in headings.items() if lv >= 3)]
        )
        if not in_code and LIST_ITEM_RE.match(line):
            items.append((len(line) - len(line.lstrip()), line))


def _find_policy_ambiguous_lines(text: str) -> list[tuple[int, str]]:
    """統合ポリシーによって変わる操作を、どちらの場合かを示さずに書いている行を返す。"""
    offenders: list[tuple[int, str]] = []
    for no, line, context in _iter_lines_with_context(text):
        rest = POLICY_NEUTRAL_RE.sub("", line)
        if not POLICY_DEPENDENT_RE.search(rest):
            continue
        # 全体一覧の再生成は local-update だけの手順なので、pr-only だけの文脈では案内できない
        markers = ("`local-update`",) if FULL_REBUILD_RE.search(rest) else ("`local-update`", "`pr-only`")
        if not any(m in context for m in markers):
            offenders.append((no, line))
    return offenders


def _required_options(script: Path) -> set[str]:
    """スクリプトが必須とする引数（--xxx）を、argparse の定義から読み取る。"""
    return {
        node.args[0].value
        for node in ast.walk(ast.parse(script.read_text(encoding="utf-8")))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "add_argument"
        and any(kw.arg == "required" and isinstance(kw.value, ast.Constant) and kw.value.value for kw in node.keywords)
    }


def _section(text: str, heading: str) -> str:
    """見出し行 heading から、同じか上位の次の見出しまでの本文を返す（コードブロック内の # は見出しとしない）。"""
    level = len(heading) - len(heading.lstrip("#"))
    body: list[str] | None = None
    in_fence = False
    for line in text.splitlines():
        if FENCE_LINE_RE.match(line):
            in_fence = not in_fence
        elif not in_fence:
            m = re.match(r"^(#+)\s", line)
            if body is not None and m and len(m.group(1)) <= level:
                break
            if body is None and line.strip() == heading:
                body = []
                continue
        if body is not None:
            body.append(line)
    if body is None:
        raise AssertionError(f"heading not found: {heading}")
    return "\n".join(body)


def _table_rows(text: str, first_column: str) -> dict[str, tuple[str, ...]]:
    """先頭の列名が first_column の表を、{先頭のセル: 残りのセル} で返す（先頭のセルに太字があれば、太字の部分だけ）。"""
    lines = text.splitlines()
    head = next(i for i, ln in enumerate(lines) if re.match(rf"\|\s*{re.escape(first_column)}\s*\|", ln))
    rows: dict[str, tuple[str, ...]] = {}
    for line in lines[head + 2 :]:
        if not line.startswith("|"):
            break
        first, *rest = (cell.strip() for cell in line.strip().strip("|").split("|"))
        bold = re.match(r"\*\*(.+?)\*\*", first)
        rows[bold.group(1) if bold else first] = tuple(rest)
    return rows


def _find_untrailed_soft_breaks(text: str) -> list[int]:
    lines = text.splitlines()
    in_fence = False
    bad_lines: list[int] = []
    block_start_re = re.compile(r"^(#{1,6}\s|```|~~~|\||>|\s*[-*+]\s|\s*\d+\.\s|<!--|---+$)")
    for i in range(len(lines) - 1):
        line = lines[i]
        nxt = lines[i + 1]
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not stripped or not nxt.strip():
            continue
        if block_start_re.match(stripped) and not re.match(r"^(\s*[-*+]\s|\s*\d+\.\s)", line):
            continue
        if block_start_re.match(nxt.strip()):
            continue
        if not line.endswith("  "):
            bad_lines.append(i + 1)
    return bad_lines


class TestUserGuideSyncAndQuality(unittest.TestCase):
    def test_user_guide_and_template_manual_exact_sync(self) -> None:
        ug_dir = REPO_ROOT / "docs" / "04.user-guide"
        manual_dir = REPO_ROOT / "template" / "management" / "01.manual"

        ug_files = sorted(p.relative_to(ug_dir).as_posix() for p in ug_dir.rglob("*") if p.is_file())
        manual_files = sorted(p.relative_to(manual_dir).as_posix() for p in manual_dir.rglob("*") if p.is_file())

        self.assertEqual(ug_files, EXPECTED_GUIDES)
        self.assertEqual(manual_files, EXPECTED_GUIDES)
        self.assertNotIn("workflow-reference.md", manual_files)

        for rel in EXPECTED_GUIDES:
            ug_bytes = (ug_dir / rel).read_bytes()
            manual_bytes = (manual_dir / rel).read_bytes()
            self.assertEqual(ug_bytes, manual_bytes, f"Mismatch between docs/04.user-guide/{rel} and template/management/01.manual/{rel}")

    def test_user_guide_links_self_contained_and_markdown_clean(self) -> None:
        ug_dir = (REPO_ROOT / "docs" / "04.user-guide").resolve()
        for rel in EXPECTED_GUIDES:
            p = ug_dir / rel
            self.assertEqual(check_utf8_lf(p), [], f"UTF-8/LF issue in {rel}")
            text = p.read_text(encoding="utf-8")

            # No ASCII control chars other than newline/tab
            bad_ctrl = [ch for ch in text if ord(ch) < 32 and ch not in ("\n", "\t")]
            self.assertEqual(bad_ctrl, [], f"Control characters found in {rel}")

            # No forbidden terms
            for term in FORBIDDEN_TERMS:
                self.assertNotIn(term, text, f"Forbidden term {term!r} found in {rel}")

            # Markdown structure & soft breaks
            self.assertEqual(check_markdown_structure(text), [], f"Structure warnings in {rel}")
            self.assertEqual(_find_untrailed_soft_breaks(text), [], f"Soft breaks without trailing two spaces in {rel}")

            # All relative links must resolve inside docs/04.user-guide/
            for link in extract_relative_links(text):
                target_str = link.path_part
                resolved = (p.parent / target_str).resolve()
                self.assertTrue(
                    resolved.is_relative_to(ug_dir),
                    f"Relative link {target_str!r} in {rel} escapes docs/04.user-guide/",
                )
                self.assertTrue(
                    resolved.is_file(),
                    f"Broken relative link {target_str!r} in {rel}",
                )

    def test_template_agents_md_links_exist_in_manual(self) -> None:
        tpl_agents = REPO_ROOT / "template" / "AGENTS.md"
        self.assertEqual(check_utf8_lf(tpl_agents), [], "UTF-8/LF issue in template/AGENTS.md")
        text = tpl_agents.read_text(encoding="utf-8")

        bad_ctrl = [ch for ch in text if ord(ch) < 32 and ch not in ("\n", "\t")]
        self.assertEqual(bad_ctrl, [], "Control characters found in template/AGENTS.md")
        for term in FORBIDDEN_TERMS:
            self.assertNotIn(term, text, f"Forbidden term {term!r} found in template/AGENTS.md")
        self.assertEqual(check_markdown_structure(text), [], "Structure warnings in template/AGENTS.md")
        self.assertEqual(_find_untrailed_soft_breaks(text), [], "Soft breaks without trailing two spaces in template/AGENTS.md")

        blocks, marker_errors = validate_markers(text)
        self.assertEqual(marker_errors, [], "Marker validation errors in template/AGENTS.md")
        self.assertEqual([(b.kind, b.label) for b in blocks], [("managed", None)])
        managed_block = extract_managed_block(text)
        self.assertTrue(managed_block.strip())

        links = extract_relative_links(text)
        all_link_paths = [lk.path_part for lk in links]
        self.assertEqual(all_link_paths, ["management/01.manual/index.md"])
        for lk in all_link_paths:
            target = REPO_ROOT / "template" / lk
            self.assertTrue(target.is_file(), f"template/AGENTS.md link missing: {lk}")

    def test_pr_template_and_new_user_guide_sections(self) -> None:
        pr_tpl = REPO_ROOT / "template" / "management" / "templates" / "pr-template.md"
        self.assertTrue(pr_tpl.is_file())
        self.assertEqual(check_utf8_lf(pr_tpl), [])
        pr_text = pr_tpl.read_text(encoding="utf-8")
        for term in FORBIDDEN_TERMS:
            self.assertNotIn(term, pr_text)

        gs_text = (REPO_ROOT / "docs" / "04.user-guide" / "01.getting-started.md").read_text(encoding="utf-8")
        self.assertIn(".gitattributes", gs_text)
        self.assertIn("pr_template", gs_text)

        ug_text = (REPO_ROOT / "docs" / "04.user-guide" / "04.user-guide.md").read_text(encoding="utf-8")
        self.assertIn("git worktree", ug_text)
        self.assertIn("GitHub Actions", ug_text)
        self.assertIn("GitLab CI", ug_text)
        for ci_kw in (
            "--mode auto",
            "--mode pr",
            "--mode integration",
            "merge_request_event",
            '$CI_PIPELINE_SOURCE == "push"',
            "branch_exists()",
            "fetch-depth: 0",
            "GIT_DEPTH: 0",
        ):
            self.assertIn(ci_kw, ug_text, f"Missing {ci_kw!r} in 04.user-guide.md")

        wm_text = (REPO_ROOT / "docs" / "04.user-guide" / "05.worker-models.md").read_text(encoding="utf-8")
        self.assertIn("正規 Antigravity", wm_text)
        self.assertIn("agy_acp_server", wm_text)

    def test_repo_gitattributes_enforces_lf_and_bat_crlf(self) -> None:
        ga = REPO_ROOT / ".gitattributes"
        self.assertTrue(ga.is_file(), "Repository root .gitattributes must exist")
        self.assertEqual(check_utf8_lf(ga), [])
        ga_lines = {line.strip() for line in ga.read_text(encoding="utf-8").splitlines() if line.strip()}
        for expected in (
            ".gitattributes text eol=lf",
            ".gitignore text eol=lf",
            "*.md text eol=lf",
            "*.json text eol=lf",
            "*.py text eol=lf",
            "*.sh text eol=lf",
            "*.toml text eol=lf",
            "*.bat text eol=crlf",
            "tools/aico text eol=lf",
            "template/tools/aico text eol=lf",
        ):
            self.assertIn(expected, ga_lines)

    def test_optional_skills_single_source_and_rename_consistency(self) -> None:
        from _lib.agents_sync import resolve_all_optional_skills_originals
        from _lib.frontmatter import parse_frontmatter
        from _lib.manifest import OPTIONAL_SKILLS

        core_dir = REPO_ROOT / "template" / ".agents" / "skills"
        opt_dir = REPO_ROOT / "template" / "management" / "templates" / "optional-skills"

        core_names = sorted(p.name for p in core_dir.iterdir() if p.is_dir())
        self.assertEqual(len(core_names), 15, core_names)
        self.assertNotIn("aico-markdown-write", core_names)
        for opt_name in OPTIONAL_SKILLS:
            self.assertNotIn(opt_name, core_names, f"Optional skill {opt_name} must not be duplicated in template/.agents/skills/")

        single_opt = sorted(p.stem for p in opt_dir.glob("*.md") if p.is_file())
        dir_opt = sorted(p.name for p in opt_dir.iterdir() if p.is_dir())
        self.assertEqual(set(single_opt) & set(dir_opt), set(), "Single .md and directory optional skills must not coexist")
        self.assertEqual(sorted(single_opt + dir_opt), sorted(OPTIONAL_SKILLS))
        self.assertEqual(len(OPTIONAL_SKILLS), 6)
        self.assertIn("aico-write-markdown", dir_opt)
        self.assertNotIn("aico-write-markdown", single_opt)

        resolved_opt, opt_errs = resolve_all_optional_skills_originals(
            opt_dir, REPO_ROOT, OPTIONAL_SKILLS, check_encoding=True
        )
        self.assertEqual(opt_errs, [], opt_errs)
        self.assertEqual(sorted(resolved_opt.keys()), sorted(OPTIONAL_SKILLS))

        for opt_name in OPTIONAL_SKILLS:
            files_map = resolved_opt[opt_name]
            self.assertIn("SKILL.md", files_map)
            for rel_key, fpath in files_map.items():
                self.assertEqual(check_utf8_lf(fpath), [], f"UTF-8/LF issue in {opt_name}/{rel_key}")
                text = fpath.read_text(encoding="utf-8")
                for term in FORBIDDEN_TERMS:
                    self.assertNotIn(term, text, f"Forbidden term {term!r} found in {opt_name}/{rel_key}")
            skill_text = files_map["SKILL.md"].read_text(encoding="utf-8")
            fm, _ = parse_frontmatter(skill_text)
            assert fm is not None
            self.assertEqual(fm.get("name"), opt_name)
            self.assertTrue(isinstance(fm.get("description"), str) and fm["description"].strip())

        agents_text = (REPO_ROOT / "template" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("優先順位", agents_text)
        self.assertIn("二重適用", agents_text)
        self.assertIn("optional_skills", agents_text)

        cs_text = (REPO_ROOT / "docs" / "04.user-guide" / "03.cheatsheet.md").read_text(encoding="utf-8")
        self.assertIn("aico-write-markdown", cs_text)
        self.assertNotIn("aico-markdown-write", cs_text)
        self.assertIn("optional_skills", cs_text)

        ug_text = (REPO_ROOT / "docs" / "04.user-guide" / "04.user-guide.md").read_text(encoding="utf-8")
        self.assertIn("aico-write-markdown", ug_text)
        self.assertIn("--disable-skills", ug_text)
        self.assertIn("二重適用", ug_text)

        # Finding 004: all 10 markdown-referencing skills explicitly forbid double-application
        ref_skill_paths = [
            core_dir / name / "SKILL.md"
            for name in (
                "aico-create-adr",
                "aico-create-ticket",
                "aico-discuss",
                "aico-review-fix",
                "aico-review",
                "aico-ticket-plan",
            )
        ] + [
            resolved_opt[name]["SKILL.md"]
            for name in (
                "aico-create-runbook",
                "aico-feedback",
                "aico-runbook-run",
                "aico-ticket-pr",
            )
        ]
        for sp in ref_skill_paths:
            stext = sp.read_text(encoding="utf-8")
            self.assertIn("aico-write-markdown", stext, f"Missing aico-write-markdown ref in {sp}")
            self.assertNotIn("aico-markdown-write", stext, f"Legacy aico-markdown-write ref in {sp}")
            self.assertIn("二重適用しない", stext, f"Missing no-double-application wording in {sp}")

    def test_skill_command_examples_include_required_options(self) -> None:
        """スキルのコードブロックにある実行例が、スクリプトの必須引数をすべて含むこと。"""
        required = {p.name: _required_options(p) for p in sorted(SCRIPTS_DIR.glob("*.py"))}
        self.assertEqual(
            required["record_review_run.py"], {"--target", "--kind", "--reviewer", "--base-commit", "--env"}
        )
        checked = 0
        missing: list[str] = []
        for name, path in _distributed_skills().items():
            in_fence = False
            for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if FENCE_LINE_RE.match(line):
                    in_fence = not in_fence
                    continue
                m = re.search(r"/scripts/([a-z_]+\.py)\b(.*)", line) if in_fence else None
                if m is None:
                    continue
                checked += 1
                lacking = required[m.group(1)] - set(re.findall(r"--[a-z][a-z-]*", m.group(2)))
                if lacking:
                    missing.append(f"{name}:{no} {m.group(1)} に {sorted(lacking)} がありません")
        self.assertGreater(checked, 0)
        self.assertEqual(missing, [], "\n".join(missing))

    def test_write_markdown_two_layer_structure_and_quality(self) -> None:
        opt_dir = REPO_ROOT / "template" / "management" / "templates" / "optional-skills"
        wm_dir = (opt_dir / "aico-write-markdown").resolve()
        self.assertFalse((opt_dir / "aico-write-markdown.md").exists())
        self.assertFalse((REPO_ROOT / "template" / ".agents" / "skills" / "aico-write-markdown").exists())
        self.assertTrue(wm_dir.is_dir())

        skill_md = wm_dir / "SKILL.md"
        guide_md = wm_dir / "references" / "writing-guide.md"
        self.assertTrue(skill_md.is_file())
        self.assertTrue(guide_md.is_file())

        # Check SKILL.md size (~65-75 lines), branching condition, UTF-8/LF, structure, and relative links
        self.assertEqual(check_utf8_lf(skill_md), [])
        skill_text = skill_md.read_text(encoding="utf-8")
        skill_lines = skill_text.splitlines()
        self.assertGreaterEqual(len(skill_lines), 65, f"SKILL.md too short: {len(skill_lines)}")
        self.assertLessEqual(len(skill_lines), 75, f"SKILL.md too long: {len(skill_lines)}")
        self.assertEqual(check_markdown_structure(skill_text), [])
        for kw in ("references/writing-guide.md", "読まない", "完結", "新規長文執筆・推敲時のみ参照"):
            self.assertIn(kw, skill_text)

        links = extract_relative_links(skill_text)
        link_paths = [lk.path_part for lk in links]
        self.assertIn("references/writing-guide.md", link_paths)
        for lk in links:
            resolved = (skill_md.parent / lk.path_part).resolve()
            self.assertTrue(resolved.is_relative_to(wm_dir), f"Link escapes skill dir: {lk.path_part}")
            self.assertTrue(resolved.is_file(), f"Broken link in aico-write-markdown/SKILL.md: {lk.path_part}")

        # Check references/writing-guide.md UTF-8/LF, line budget (~90-100), and zero structure warnings
        self.assertEqual(check_utf8_lf(guide_md), [])
        guide_text = guide_md.read_text(encoding="utf-8")
        guide_lines = guide_text.splitlines()
        self.assertGreaterEqual(len(guide_lines), 90, f"writing-guide.md too short: {len(guide_lines)}")
        self.assertLessEqual(len(guide_lines), 100, f"writing-guide.md too long: {len(guide_lines)}")
        self.assertEqual(check_markdown_structure(guide_text), [])
        for term in FORBIDDEN_TERMS:
            self.assertNotIn(term, skill_text)
            self.assertNotIn(term, guide_text)

    def test_skill_overlay_docs_and_examples_consistency(self) -> None:
        agents_text = (REPO_ROOT / "template" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("management/custom/skills/<skill-name>.md", agents_text)
        self.assertIn("スキル別オーバーレイ", agents_text)
        self.assertLessEqual(len(agents_text.splitlines()), 40)

        cs_text = (REPO_ROOT / "docs" / "04.user-guide" / "03.cheatsheet.md").read_text(encoding="utf-8")
        self.assertIn("management/custom/skills/<skill-name>.md", cs_text)

        ug_text = (REPO_ROOT / "docs" / "04.user-guide" / "04.user-guide.md").read_text(encoding="utf-8")
        for expected in (
            "management/custom/skills/<skill-name>.md",
            "<!-- AICO:OVERRIDE:BEGIN -->",
            "GitHub Issues",
            "ADR 起票基準",
            "aico-create-ticket.md",
            "aico-create-adr.md",
            "aico-review.md",
            "独自",
        ):
            self.assertIn(expected, ug_text, f"Missing {expected!r} in 04.user-guide.md")

    def test_context_policy_three_layer_and_session_reset_consistency(self) -> None:
        agents_text = (REPO_ROOT / "template" / "AGENTS.md").read_text(encoding="utf-8")
        for expected in (
            "親セッションは",
            "再委譲せず",
            "3 ファイル以上",
            "必須 3 語",
            "ゴール",
            "対象範囲",
            "変更可否",
            "現在ブランチ",
            "/clear",
            "aico-ticket-status",
        ):
            self.assertIn(expected, agents_text, f"Missing {expected!r} in template/AGENTS.md")

        core_skills = sorted((REPO_ROOT / "template" / ".agents" / "skills").glob("*/SKILL.md"))
        opt_root = REPO_ROOT / "template" / "management" / "templates" / "optional-skills"
        opt_single = sorted(opt_root.glob("*.md"))
        opt_dirs = sorted(opt_root.glob("*/SKILL.md"))
        self.assertEqual(
            {p.stem for p in opt_single} & {p.parent.name for p in opt_dirs},
            set(),
            "Single .md and directory optional skills must not coexist",
        )
        opt_skills = opt_single + opt_dirs
        self.assertEqual(len(core_skills), 15)
        self.assertEqual(len(opt_skills), 6)
        for sp in core_skills + opt_skills:
            stext = sp.read_text(encoding="utf-8")
            self.assertNotIn("以下の5項目をプロンプトへ明示する", stext, f"Legacy 5-item block remains in {sp}")
            self.assertNotIn("5項目委譲規約", stext, f"Legacy 5-item wording remains in {sp}")
            self.assertNotIn("3段階フォールバック", stext, f"Legacy 3-stage fallback remains in {sp}")

        workers_dir = REPO_ROOT / "template" / "management" / "templates" / "workers"
        for name in ("worker-high.md", "worker-middle.md", "worker-low.md"):
            wtext = (workers_dir / name).read_text(encoding="utf-8")
            for expected in ("再委譲せず", "## 返却プロトコル", "## 共通停止条件"):
                self.assertIn(expected, wtext, f"Missing {expected!r} in {name}")

        for review_skill in ("aico-review", "aico-review-recheck"):
            rtext = (REPO_ROOT / "template" / ".agents" / "skills" / review_skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("`review/`", rtext, f"Missing review/ edit scope in {review_skill}")
            self.assertIn("1 行サマリ", rtext, f"Missing 1-line summary return protocol in {review_skill}")

        for trigger_skill in ("aico-ticket-plan", "aico-ticket-design", "aico-ticket-implement", "aico-review-fix"):
            ttext = (REPO_ROOT / "template" / ".agents" / "skills" / trigger_skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("セッションリセット案内を適用", ttext, f"Missing session reset trigger in {trigger_skill}")

        for guide_name in ("02.tutorial.md", "04.user-guide.md"):
            gtext = (REPO_ROOT / "template" / "management" / "01.manual" / guide_name).read_text(encoding="utf-8")
            self.assertIn("/clear", gtext, f"Missing /clear guidance in {guide_name}")

    def test_markdown_bullets_unified_to_hyphen_in_scope(self) -> None:
        targets = (
            sorted((REPO_ROOT / "template").rglob("*.md"))
            + sorted((REPO_ROOT / "docs").rglob("*.md"))
            + [
                REPO_ROOT / "installer" / "migrations" / "README.md",
                REPO_ROOT / "README.md",
                REPO_ROOT / "AGENTS.md",
            ]
        )
        fence_re = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")
        bullet_re = re.compile(r"^[ \t]*\* ")
        bq_bullet_re = re.compile(r"^[ \t]*(?:>[ \t]*)+\* ")

        offenders: list[str] = []
        root_agents = REPO_ROOT / "AGENTS.md"
        for p in targets:
            self.assertTrue(p.is_file(), f"Missing scope markdown file: {p}")
            in_fence = False
            fence_char = ""
            fence_len = 0
            fence_lang = ""
            in_aico = False
            for idx, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                if p == root_agents:
                    if line.strip() == "<!-- AICO:BEGIN -->":
                        in_aico = True
                        continue
                    if line.strip() == "<!-- AICO:END -->":
                        in_aico = False
                        continue
                    if in_aico:
                        continue
                fm = fence_re.match(line)
                if fm:
                    marker, rest = fm.group(1), fm.group(2).strip()
                    if not in_fence:
                        in_fence = True
                        fence_char = marker[0]
                        fence_len = len(marker)
                        fence_lang = rest.split()[0].lower() if rest else ""
                    elif marker[0] == fence_char and len(marker) >= fence_len and not rest:
                        in_fence = False
                        fence_lang = ""
                    continue
                if not in_fence or fence_lang == "markdown":
                    if bullet_re.match(line) or bq_bullet_re.match(line):
                        offenders.append(f"{p.relative_to(REPO_ROOT).as_posix()}:{idx}: {line}")

        self.assertEqual(offenders, [], "Unexpected `* ` bullet lines:\n" + "\n".join(offenders))

        for tpl_name in ("ticket-index.md", "ticket-plan.md", "pr-template.md"):
            tpl_text = (REPO_ROOT / "template" / "management" / "templates" / tpl_name).read_text(encoding="utf-8")
            self.assertIn("- [ ] ", tpl_text, f"Missing `- [ ] ` in {tpl_name}")
            self.assertNotIn("* [ ] ", tpl_text, f"Legacy `* [ ] ` remains in {tpl_name}")

        wm_skill = (
            REPO_ROOT / "template" / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertIn("`- ` を標準", wm_skill)
        wm_tip = (REPO_ROOT / "docs" / "01.tips" / "write-markdown.md").read_text(encoding="utf-8")
        self.assertIn("`- ` を標準", wm_tip)

    def test_unified_wrapper_entrypoint_docs_and_permissions(self) -> None:
        tpl_aico = REPO_ROOT / "template" / "tools" / "aico"
        tpl_legacy_sh = REPO_ROOT / "template" / "tools" / "aico.sh"
        self.assertFalse(tpl_aico.is_symlink(), "template/tools/aico must not be a symlink")
        self.assertTrue(tpl_aico.is_file(), "template/tools/aico must exist as a regular file")
        self.assertEqual(check_utf8_lf(tpl_aico), [], "template/tools/aico must be UTF-8/LF")
        self.assertFalse(
            tpl_legacy_sh.exists() or tpl_legacy_sh.is_symlink(),
            "template/tools/aico.sh must not exist",
        )

        # Verify Git index mode 100755 across all OSes, plus POSIX exec bit on non-Windows
        ls_out = git(REPO_ROOT, "ls-files", "--stage", "template/tools/aico").stdout.strip()
        self.assertTrue(
            ls_out.startswith("100755 "),
            f"template/tools/aico must be staged as 100755 in Git, got: {ls_out!r}",
        )
        if os.name != "nt":
            self.assertNotEqual(tpl_aico.stat().st_mode & 0o111, 0)

        gs_text = (REPO_ROOT / "docs" / "04.user-guide" / "01.getting-started.md").read_text(encoding="utf-8")
        self.assertIn("tools/aico text eol=lf", gs_text)

        no_legacy_sh_files = [
            REPO_ROOT / "README.md",
            REPO_ROOT / "template" / "AGENTS.md",
            REPO_ROOT / "docs" / "02.policy" / "07.script-policy.md",
            REPO_ROOT / "docs" / "03.spec" / "01.directory-and-naming.md",
            REPO_ROOT / "docs" / "03.spec" / "07.scripts.md",
            *sorted((REPO_ROOT / "docs" / "04.user-guide").glob("*.md")),
            *sorted((REPO_ROOT / "template" / "management" / "01.manual").glob("*.md")),
        ]
        for doc_path in no_legacy_sh_files:
            self.assertTrue(doc_path.is_file(), f"Missing doc file: {doc_path}")
            self.assertNotIn(
                "tools/aico.sh",
                doc_path.read_text(encoding="utf-8"),
                f"Legacy tools/aico.sh remains in {doc_path.relative_to(REPO_ROOT).as_posix()}",
            )

        adopt_text = (REPO_ROOT / "docs" / "03.spec" / "08.adoption-and-migration.md").read_text(encoding="utf-8")
        self.assertIsNone(
            re.search(r"tools/aico\.sh\s+\w+", adopt_text),
            "Command invocation example 'tools/aico.sh <cmd>' remains in docs/03.spec/08.adoption-and-migration.md",
        )

        agents_text = (REPO_ROOT / "template" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("`tools/aico`・`tools/aico.bat`", agents_text)
        self.assertIn("`.gitattributes`（`# AICO:BEGIN`〜`# AICO:END` 内）", agents_text)
        self.assertNotIn("tools/aico.*", agents_text)
        self.assertLessEqual(len(agents_text.splitlines()), 40)

        tpl_ga = REPO_ROOT / "template" / ".gitattributes"
        self.assertFalse(tpl_ga.is_symlink(), "template/.gitattributes must not be a symlink")
        self.assertTrue(tpl_ga.is_file(), "template/.gitattributes must exist as a regular file")
        self.assertEqual(check_utf8_lf(tpl_ga), [], "template/.gitattributes must be UTF-8/LF without BOM")
        tpl_ga_lines = [line.strip() for line in tpl_ga.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(
            tpl_ga_lines,
            [
                "# AICO:BEGIN",
                "/tools/aico text eol=lf",
                "/tools/aico.bat text eol=crlf",
                "# AICO:END",
            ],
        )


class TestIntegrationPolicyDocs(unittest.TestCase):
    """統合ポリシー（local-update / pr-only）別の記述が、規約・スキル・ガイドで崩れていないことの検査。"""

    # 統合ブランチを前提条件に持つスキル（local-update）
    INTEGRATION_BRANCH_SKILLS = (
        "aico-archive",
        "aico-create-adr",
        "aico-create-runbook",
        "aico-create-ticket",
        "aico-discuss",
        "aico-review",
        "aico-review-fix",
        "aico-review-recheck",
        "aico-review-triage",
        "aico-runbook-run",
        "aico-ticket-close",
    )
    REBUILD_COMMAND = "uv run <管理ルート>/scripts/rebuild_indexes.py --json"
    # 一覧再生成のコマンドを、コードブロックで示すスキルと、本文中で示すスキル
    REBUILD_COMMAND_SKILLS = (
        "aico-create-runbook",
        "aico-create-ticket",
        "aico-discuss",
        "aico-ticket-cancel",
        "aico-ticket-close",
    )
    REBUILD_INLINE_SKILLS = ("aico-create-adr", "aico-runbook-run")

    @classmethod
    def setUpClass(cls) -> None:
        cls.skills = {name: p.read_text(encoding="utf-8") for name, p in _distributed_skills().items()}

    def _assert_in_order(self, text: str, *parts: str) -> None:
        pos = 0
        for part in parts:
            found = text.find(part, pos)
            self.assertGreaterEqual(found, 0, f"{part!r} が、期待した順序で見つかりません: {parts}")
            pos = found + len(part)

    def _assert_patterns(self, text: str, items: dict[str, tuple[str, ...]], label: str) -> None:
        missing = [
            f"{item}: {pat}" for item, pats in items.items() for pat in pats if not re.search(pat, text, re.MULTILINE)
        ]
        self.assertEqual(missing, [], f"{label} に必要な記述がありません:\n" + "\n".join(missing))

    def test_template_agents_md_describes_both_policies(self) -> None:
        # 40 行以内であることは test_skill_overlay_docs_and_examples_consistency で検査する
        text = (REPO_ROOT / "template" / "AGENTS.md").read_text(encoding="utf-8")
        lines = text.splitlines()
        head = next(i for i, ln in enumerate(lines) if ln.startswith("- **統合ポリシーとブランチ責務**"))
        self._assert_patterns(
            lines[head],
            {"参照先と既定値": (r"management/aico-manifest\.json", r"`integration_policy`", r"未記載は `local-update`")},
            "AGENTS.md（統合ポリシーとブランチ責務）",
        )
        bullets = {m.group(1): ln for ln in lines[head + 1 : head + 3] if (m := re.match(r"^  - \*\*`([a-z-]+)`", ln))}
        self.assertEqual(sorted(bullets), ["local-update", "pr-only"])
        self._assert_patterns(
            bullets["local-update"],
            {
                "統合ブランチで行う作業": (r"議事録・ADR・Runbook・起票・全体一覧更新は統合ブランチ",),
                "作業ブランチで行う作業": (r"個別チケット進行・成果物・レビュー記録は作業ブランチ",),
            },
            "AGENTS.md（local-update）",
        )
        self._assert_patterns(
            bullets["pr-only"],
            {
                "統合ブランチの扱い": (r"統合ブランチでは何も変更せず", r"PR / MR で取り込む"),
                "作業ブランチで行う作業": (r"チケットは起票から完了確定まで作業ブランチ", r"後続チケットと ADR も同じブランチ"),
                "管理用ブランチで行う作業": (
                    r"議事録・ADR・Runbook・アーカイブ・AIco 更新と、起票のみの先行マージは、管理用ブランチ",
                    r"最新の統合ブランチから作り、統合した後は使い回さない",
                ),
                "全体一覧の扱い": (r"全体一覧は固定の案内文のため更新せず",),
            },
            "AGENTS.md（pr-only）",
        )
        self._assert_patterns(
            lines[head + 3],
            {
                "両方の統合ポリシーに共通であること": (r"^  - \*\*別の作業へ移るとき（共通）\*\*",),
                "場面（同じチケットの着手は含めない）": (r"別のチケットや記録.*を扱うためにブランチを切り替える場合は、先に",),
                "コミットの前の確認と、コミット先": (r"人間の了承を得て、未コミットの変更をその作業のブランチへコミットする",),
            },
            "AGENTS.md（別の作業へ移るとき）",
        )
        self._assert_patterns(
            lines[head + 4],
            {
                "両方の統合ポリシーに共通であること": (r"^  - \*\*統合ブランチの最新化（共通）\*\*",),
                "リモートがない場合は対象にしないこと": (r"リモートがある場合は",),
                "場面": (r"ブランチを作る前", r"統合ブランチを取り込む前", r"変更ファイルを更新する前"),
                "最新にする方法": (r"`git pull --ff-only`", r"`git fetch origin <統合ブランチ>:<統合ブランチ>`"),
                "未 push のコミットがある場合を、統合ポリシー別に示すこと": (r"未 push のコミットがある場合は、次のとおりとする",),
            },
            "AGENTS.md（統合ブランチの最新化）",
        )
        unpushed = {m.group(1): ln for ln in lines[head + 5 : head + 7] if (m := re.match(r"^    - \*\*`([a-z-]+)`", ln))}
        self.assertEqual(sorted(unpushed), ["local-update", "pr-only"])
        self._assert_patterns(
            unpushed["local-update"],
            {
                "リモートだけにあるコミットの確かめ方": (r"`git log <統合ブランチ>\.\.origin/<統合ブランチ>` で確かめ、",),
                "リモートだけにあるコミットがない場合": (r"リモートだけにあるコミットがなければ、そのまま進める",),
                "ある場合": (r"あれば、人間に確認したうえで、途中の変更をコミットし、統合ブランチ上で取り込む（`git merge origin/<統合ブランチ>` を勧める",),
                "rebase を選んだ場合": (r"rebase の場合は、.*作業ブランチも、統合ブランチの上へ rebase する",),
            },
            "AGENTS.md（未 push のコミットがある場合・local-update）",
        )
        self._assert_patterns(
            unpushed["pr-only"],
            {
                "進めないこと": (r"進めずに人間に確認する",),
                "コマンドが成功した場合の確かめ方": (r"`git log origin/<統合ブランチ>\.\.<統合ブランチ>` でも確かめる",),
            },
            "AGENTS.md（未 push のコミットがある場合・pr-only）",
        )
        start = next(ln for ln in lines if ln.startswith("- **開始・再開時の実物照合**"))
        self.assertIn("`management/index.md` は `local-update` での", start)

    def test_skills_state_policy_for_integration_branch_and_index_operations(self) -> None:
        self.assertEqual(len(self.skills), 21, sorted(self.skills))
        offenders = [
            f"{_distributed_skills()[name].relative_to(REPO_ROOT).as_posix()}:{no}: {line.strip()}"
            for name, text in self.skills.items()
            for no, line in _find_policy_ambiguous_lines(text)
        ]
        self.assertEqual(
            offenders,
            [],
            "統合ブランチでの実行や、一覧・ダッシュボードの更新を求める文に、統合ポリシーの指定がありません"
            "（同じ行・親の箇条書き・小見出しのいずれかで `local-update` / `pr-only` を示す）:\n" + "\n".join(offenders),
        )

    def test_policy_statement_checker_detects_ambiguous_lines(self) -> None:
        """上の検査が、指定のない文を見逃さず、指定のある文を誤って挙げないこと。"""
        ambiguous = (
            "description: 統合ブランチ上でチケットを起票し、一覧を更新する。",
            "- 現在の Git ブランチが `integration_branch` であること。",
            "4. `rebuild_indexes.py` で一覧およびダッシュボードを再生成する。",
            "- 一覧再生成の結果",
            "- 統合ブランチとの差分を確認し、統合ブランチへ切り替える。",
            "1. ローカルマージを案内する。",
            # pr-only だけの文脈では、全体一覧の再生成を案内できない
            "- `pr-only` では、`rebuild_indexes.py` で一覧を再生成する。",
            # 兄弟の項目・前の節・コードブロック内の指定は、文脈に含めない
            "- `local-update` の場合\n- 統合ブランチ上であること。",
            "### 1. `local-update` の場合\n\n### 2. 反映後\n\n- 統合ブランチ上で行う。",
            "```bash\n### `local-update`\n```\n\n- 統合ブランチ上で行う。",
        )
        for text in ambiguous:
            with self.subTest(ambiguous=text):
                last = len(text.splitlines())
                self.assertEqual([no for no, _ in _find_policy_ambiguous_lines(text)], [last])
        for text in (
            "- `local-update` では統合ブランチ、`pr-only` では管理用ブランチであること。",
            "4. `local-update` では、一覧を再生成する。\n   ```bash\n   uv run rebuild_indexes.py --json\n   ```",
            "### 2. 統合ブランチ側（`local-update` のみ）\n\n1. `rebuild_indexes.py` を実行する。",
            "| 状態 | `local-update` | `pr-only` |\n| :--- | :--- | :--- |\n| 未着手 | 統合ブランチ | 管理用ブランチ |",
            "- `rebuild_indexes.py --scope reviews --target <対象>` で指摘一覧を再生成する。",
            "- 統合ブランチとの差分から更新する。",
        ):
            with self.subTest(allowed=text):
                self.assertEqual(_find_policy_ambiguous_lines(text), [])

    def test_local_update_prerequisites_and_rebuild_commands_are_kept(self) -> None:
        integration = re.compile(r"`local-update`(?:(?!`pr-only`).)*(?:`integration_branch`|統合ブランチ)")
        for name in self.INTEGRATION_BRANCH_SKILLS:
            with self.subTest(prerequisite=name):
                self.assertRegex(_section(self.skills[name], "## 前提条件"), integration)
        for name in self.INTEGRATION_BRANCH_SKILLS:
            if name not in ("aico-create-ticket", "aico-ticket-close"):  # この 2 件は作業ブランチで実行する
                with self.subTest(pr_only_prerequisite=name):
                    self.assertRegex(_section(self.skills[name], "## 前提条件"), r"`pr-only`.*管理用ブランチ")

        commands = {
            name: sum(line.strip() == self.REBUILD_COMMAND for line in text.splitlines())
            for name, text in self.skills.items()
        }
        self.assertEqual(
            {name: n for name, n in commands.items() if n}, {name: 1 for name in self.REBUILD_COMMAND_SKILLS}
        )
        for name in self.REBUILD_COMMAND_SKILLS + self.REBUILD_INLINE_SKILLS:
            with self.subTest(rebuild=name):
                contexts = [
                    context
                    for _, line, context in _iter_lines_with_context(_section(self.skills[name], "## 手順"))
                    if FULL_REBUILD_RE.search(line)
                ]
                self.assertTrue(contexts)
                for context in contexts:
                    self.assertIn("`local-update`", context)
                # 必要な場合だけ行う手順の子項目にすると、そのほかの場合は再生成しなくてよいと読める
                steps = [
                    ln
                    for ln in _section(self.skills[name], "## 手順").splitlines()
                    if FULL_REBUILD_RE.search(ln) and ln.strip() != self.REBUILD_COMMAND
                ]
                self.assertEqual([ln for ln in steps if not re.match(r"\d+\. ", ln)], [])
        self.assertRegex(_section(self.skills["aico-archive"], "## 手順"), r"`local-update` では、一覧再生成も同時に行われる")

    def test_rules_repeated_in_several_documents_agree(self) -> None:
        """規約・スキル・方針・仕様書・ガイドへ重複して書いている決まりが、片方だけ変わっていないこと。

        スキルの手順の順序と、ブランチの表は、ほかのテストで検査する。
        """
        texts = dict(self.skills)
        for rule, places in SHARED_RULES.items():
            for doc in {doc for doc, _, _ in places} - texts.keys():
                texts[doc] = (REPO_ROOT / doc).read_text(encoding="utf-8")
            with self.subTest(rule=rule):
                missing = [
                    f"{doc}「{heading.lstrip('# ')}」: {pattern}"
                    for doc, heading, pattern in places
                    if not _states_rule(pattern, _section(texts[doc], heading))
                ]
                self.assertEqual(
                    missing,
                    [],
                    "決まりの内容か、要となる語が変わっています。決まりを変える場合は、次の文書もあわせて直してください: "
                    + "、".join(sorted({doc for doc, _, _ in places})),
                )

    def test_integration_branch_is_updated_only_by_commands_that_stop_on_divergence(self) -> None:
        """統合ブランチを最新にするコマンドが、どの文書でも、リモートと分岐していれば止まる形であること。

        引数のない `git fetch` は、手元の統合ブランチを変えない。ほかのブランチを探す前に行う、下の形の文だけに使う。
        """
        before_search = re.compile(
            r"(?:^ *- |(?<=。))(?:リモートがある場合は、先に|別の clone から push されたブランチは、) ?`git fetch` する"
        )
        stops = re.compile(r"git pull --ff-only(?![\w-])|git fetch origin ([^\s:`]+):\1(?![\w-])")
        forced = re.compile(r" (?:--force|-f)(?![\w-])")
        paths = [REPO_ROOT / AGENTS_MD, REPO_ROOT / "README.md", *_distributed_skills().values()]
        for folder in ("docs/02.policy", "docs/03.spec", "docs/04.user-guide", "template/management/templates"):
            paths += sorted((REPO_ROOT / folder).rglob("*.md"))
        commands = [
            (f"{path.relative_to(REPO_ROOT).as_posix()}:{no}", m.group(0))
            for path in paths
            for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
            # CI で統合ブランチの参照だけを取得する説明と、タグの衝突の説明は対象外
            if not re.search(r"refs/remotes/|タグ上書き", line)
            for m in re.finditer(r"git (?:pull|fetch|reset --hard)(?![\w-])[^`]*", before_search.sub("", line))
        ]
        self.assertGreater(len(commands), 10)
        self.assertEqual([c for c in commands if not stops.match(c[1]) or forced.search(c[1])], [])
        # 文の途中にあるものは、統合ブランチを最新にする方法を述べた文かもしれないため、認めない
        for text in ("最新にする方法は、リモートがある場合は、先に `git fetch` する", "- 作業の前に、`git fetch` する"):
            self.assertEqual(before_search.sub("", text), text)

    def test_guide_examples_check_integration_branch_before_using_it(self) -> None:
        """ガイドのコマンド例が、途中の変更と直接のコミットを確かめてから、ブランチを作り、統合ブランチを取り込むこと。

        必要な章だけを読んで進める人がいるため、確かめるコマンドは、すべての例に書く。
        """
        update = ("git switch main", "git pull --ff-only", "git log origin/main..main")
        create, merge = re.compile(r"git (?:switch -c|checkout -b) (?!main\b)"), re.compile(r"git merge main\b")
        found = {"create": 0, "merge": 0}
        offenders: list[str] = []
        for path in sorted((REPO_ROOT / "docs" / "04.user-guide").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            for block in re.findall(r"^ *```bash\n(.*?)^ *```$", text, re.MULTILINE | re.DOTALL):
                commands = [ln.strip() for ln in block.splitlines()]
                for i, command in enumerate(commands):
                    if create.match(command):
                        kind, required = "create", ("git status", *update)
                    elif merge.match(command):
                        kind, required = "merge", update
                    else:
                        continue
                    found[kind] += 1
                    before = iter(commands[:i])
                    if not all(cmd in before for cmd in required):  # この順に並んでいること
                        offenders.append(f"{path.name}: {command}")
        self.assertEqual(offenders, [], "次の例の前に、確かめるコマンドがこの順にありません: " + " → ".join(("git status", *update)))
        self.assertGreaterEqual(found["create"], 8)
        self.assertGreaterEqual(found["merge"], 1)

    def test_guide_worktree_examples_create_the_branch(self) -> None:
        """ガイドの `git worktree add` の例が、まだない作業ブランチを、統合ブランチから作る形であること。"""
        commands = [
            command
            for path in sorted((REPO_ROOT / "docs" / "04.user-guide").glob("*.md"))
            for command in re.findall(r"git worktree add[^`\n]*", path.read_text(encoding="utf-8"))
        ]
        self.assertGreaterEqual(len(commands), 2)
        self.assertEqual([c for c in commands if not re.fullmatch(r"git worktree add -b \S+ \.\./\S+ main", c)], [])
        # 起票をコミットする前に実行すると、新しい作業フォルダに、チケットの記録が入らない。最初の例より前に書く
        guide = (REPO_ROOT / GUIDE_COMMON).read_text(encoding="utf-8")
        before, example, _ = _section(guide, "## 5. 並列運用と `git worktree` の実践（任意）").partition("git worktree add -b ")
        self.assertTrue(example)
        self.assertIn("直接コミット型では、統合ブランチで起票をコミットした後に、次の例のとおり実行してください", before)

    def test_shared_rule_checker_rejects_negated_statements(self) -> None:
        """上の検査が、要となる語を残したまま後ろで否定した文を、同じ決まりとみなさないこと。"""
        pattern = r"未コミットの変更をコミットする"
        for text, expected in (
            ("未コミットの変更をコミットする。", True),
            ("未コミットの変更をコミットすること（コミットする必要がない場合を除く）。", True),
            ("未コミットの変更をコミットする。push する必要はない。", True),
            ("未コミットの変更をコミットする。push は不要である。", True),
            ("未コミットの変更をコミットする必要はない。", False),
            ("未コミットの変更をコミットする必要もない。", False),
            ("未コミットの変更をコミットする必要ない。", False),
            ("未コミットの変更をコミットすることは不要である。", False),
            ("未コミットの変更をコミットするとは限らない。", False),
            ("変更はそのままにする。", False),
        ):
            with self.subTest(text=text):
                self.assertIs(_states_rule(pattern, text), expected)

    def test_closing_reviews_hand_over_to_ticket_close(self) -> None:
        for name in ("aico-review", "aico-review-triage", "aico-review-recheck"):
            for heading in ("## 手順", "## 完了条件と状態更新"):
                with self.subTest(skill=name, section=heading):
                    lines = [ln for ln in _section(self.skills[name], heading).splitlines() if "`closing`" in ln]
                    self.assertEqual(len(lines), 1, lines)
                    self.assertRegex(lines[0], r"`closing` (?:の場合|時)は変更せず、?\s?`aico-ticket-close`")
            with self.subTest(skill=name, check="no direct completion"):
                self.assertNotRegex(self.skills[name], r"closing / done|phase_status[:=]\s?done")

        # 引き継がれた側は、レビュー後の状態のまま受け付け、変更ファイルと DoD の更新からやり直す
        close = self.skills["aico-ticket-close"]
        self.assertRegex(
            _section(close, "## 前提条件"),
            r"レビューを終えた場合：`phase_status` が `reviewing`・`triaging`・`re-reviewing` のまま実行する",
        )
        prepare = _section(close, "### 1. 作業ブランチ側（クロージング準備）")
        self._assert_in_order(
            prepare,
            "以下を最初からやり直す",
            "update_changed_files.py --ticket",
            "## DoD（完了の定義）",
            "--set status=done --set phase=closing --set phase_status=done",
        )

    def test_review_steps_and_status_rereading_conditions_match(self) -> None:
        """aico-ticket-status の読み替えが前提とする記録の順序（指摘 → 実施記録 → 指摘一覧）を固定する。

        この順序どおりに実行した結果は、test_daily_scripts.py の TestPolicyProcedures で検査する。
        """
        rebuild = "rebuild_indexes.py --scope reviews --target <対象>"
        self._assert_in_order(
            _section(self.skills["aico-review-recheck"], "## 手順"),
            "`status: done` へ更新",
            "create_review_finding.py --target",
            "record_review_run.py --kind recheck",
            rebuild,
            "`phase_status: triaging`",
        )
        self._assert_in_order(
            _section(self.skills["aico-review-triage"], "## 手順"),
            "--set status=<in-progress|cancelled>",
            rebuild,
            "`phase_status: fixing`",
        )
        for heading in (
            "### 1. チケットおよび Runbook 実施記録：独立 AI レビュー（`review/` 管理あり）",
            "### 2. チケットおよび Runbook 実施記録：人間レビュー指摘の記録モード",
        ):
            with self.subTest(section=heading):
                self._assert_in_order(
                    _section(self.skills["aico-review"], heading),
                    "create_review_finding.py --target",
                    "record_review_run.py",
                    rebuild,
                    "phase_status",
                )
        for skill, heading, kind in (
            ("aico-review", "### 1. チケットおよび Runbook 実施記録：独立 AI レビュー（`review/` 管理あり）", "initial"),
            ("aico-review", "### 2. チケットおよび Runbook 実施記録：人間レビュー指摘の記録モード", "initial"),
            ("aico-review-recheck", "## 手順", "recheck"),
        ):
            with self.subTest(skill=skill, kind=kind, section=heading):
                self.assertIn(
                    f"/scripts/record_review_run.py --target <対象> --kind {kind} [--round <N>]",
                    _section(self.skills[skill], heading),
                )
        self._assert_patterns(
            _section(self.skills["aico-ticket-status"], "## 手順"),
            {
                "対象の状態（修正中の fixing を含まない）": (
                    r"`phase_status` が `reviewing`・`triaging`・`re-reviewing` のまま残るため",
                    r"この 3 つのいずれかで",
                ),
                "条件をすべて満たす場合だけ読み替えること": (r"条件をすべて満たす場合は、`aico-ticket-close` を案内する",),
                "指摘ファイルの条件": (r"^ +- 指摘ファイルに、未解決（`open` / `in-progress`）の指摘がない",),
                "指摘一覧の条件": (r"^ +- `review/index\.md` の `## 指摘一覧` にも、未解決の指摘がない",),
                "実施記録の条件": (
                    r"^ +- `phase_status` が `reviewing` の場合は、`review/index\.md` の `## レビュー実施記録` の最後の行が、"
                    r"`closing` の「初回レビュー」である",
                ),
                "完了・中止済みで未統合の場合": (r"`pr-only` で完了・中止済みのチケット.*再実行せず PR / MR の統合待ち",),
                "未マージの進行中チケットの探し方": (r"PR / MR 一覧と作業ブランチの一覧で対象を探し",),
            },
            "aico-ticket-status",
        )

    def test_branch_tables_show_branches_accepted_by_scripts(self) -> None:
        """起票と中止のブランチの表を固定する。値を誤ると、スクリプトに拒否される操作を案内してしまう。"""
        cancel = _table_rows(_section(self.skills["aico-ticket-cancel"], "### 1. 中止確定"), "チケットの状態")
        self.assertEqual(
            cancel,
            {  # local-update, pr-only
                "着手済み（`in-progress`）": ("作業ブランチ", "作業ブランチ"),
                "未着手（`open`）で、未統合": ("統合ブランチ", "起票したブランチ"),
                "未着手（`open`）で、統合済み": ("統合ブランチ", "管理用ブランチ"),
            },
        )
        spec = (REPO_ROOT / "docs" / "03.spec" / "04.branching.md").read_text(encoding="utf-8")
        self.assertEqual(
            _table_rows(_section(spec, "#### 中止"), "チケットの状態"),
            {state: (pr_only,) for state, (_, pr_only) in cancel.items()},
        )
        guide = (REPO_ROOT / GUIDE_PR_ONLY).read_text(encoding="utf-8")
        self.assertEqual(
            _table_rows(_section(guide, "## 7. チケットを中止する"), "チケットの状態"),
            {
                "着手済み": ("作業ブランチ",),
                "未着手で、起票がまだ統合されていない": ("起票したブランチ",),
                "未着手で、起票が統合済み": ("新しい管理用ブランチ",),
            },
        )
        create = _section(self.skills["aico-create-ticket"], "### `pr-only` でのブランチの準備")
        later = "着手時に作成する作業ブランチ名"
        self.assertEqual(
            _table_rows(create, "場面"),
            {  # 起票するブランチ, --branch に指定する名前
                "1 PR 完結": ("新しい作業ブランチ", "現在の作業ブランチ名"),
                "起票のみの先行マージ": ("新しい管理用ブランチ", later),
                "未マージの議事録・ADR・Runbook 実施記録・親チケットを参照する場合": ("参照する記録がある管理用ブランチ", later),
                "作業中に生じた後続チケット": ("現在の作業ブランチ", later),
            },
        )

    def test_search_commands_in_skills_match_spec(self) -> None:
        """子と、アーカイブの前に統合するブランチを探すコマンドが、スキルと仕様書で同じであること（末尾の `--` も含む）。

        コマンドの動作は、test_daily_scripts.py の TestPolicyProcedures で、スキルに書いたとおりに実行して検査する。
        """
        children = [
            'git grep --untracked -l "parent: <チケットID>$"',
            """git grep -l "parent: <チケットID>$" $(git for-each-ref --format='%(refname)' refs/heads refs/remotes) --""",
        ]
        references = [
            "git branch -a --format='%(refname:short)' --no-merged HEAD",
            "git diff --name-only -G'<記録ID>' HEAD...<ブランチ> -- <管理ルート>",
            "git diff --name-only HEAD...<ブランチ> -- <対象記録のパス>",
        ]
        spec = (REPO_ROOT / SPEC_SKILLS).read_text(encoding="utf-8")
        for skill, commands in (
            ("aico-ticket-cancel", children),
            ("aico-ticket-close", children),
            ("aico-archive", references),
        ):
            with self.subTest(skill=skill):
                blocks = re.findall(r"^ *```bash\n(.*?)^ *```$", self.skills[skill], re.MULTILINE | re.DOTALL)
                lines = [ln.strip() for block in blocks for ln in block.splitlines()]
                self.assertEqual([ln for ln in lines if ln.startswith("git ")], commands)
                if skill != "aico-ticket-close":  # 仕様書では、探し方を aico-ticket-cancel にまとめている
                    written = re.findall(r"`(git (?:grep|branch|diff) [^`]+)`", _section(spec, f"#### `{skill}`"))
                    self.assertEqual(written, commands)

    def test_step_numbers_point_to_the_intended_steps(self) -> None:
        """「手順 N」と書いた箇所が、意図した手順を指していること（手順を加えたり並べ替えたりしたときの直し忘れを見つける）。"""

        def steps(text: str, heading: str) -> dict[str, str]:
            """番号付きの手順を、{番号: 子項目を含む全文} で返す。"""
            parts = re.split(r"^(\d+)\. ", _section(text, heading), flags=re.MULTILINE)
            return dict(zip(parts[1::2], parts[2::2]))

        close, cancel, archive = (self.skills[name] for name in ("aico-ticket-close", "aico-ticket-cancel", "aico-archive"))
        prepare = steps(close, "### 1. 作業ブランチ側（クロージング準備）")
        integrate = steps(close, "### 2. 統合ブランチ側（統合と一覧再生成、`local-update` のみ。手順 1 は `pr-only` でも行う）")
        conflict = r"競合した場合は、項目ごとに、次のとおり解消する"
        after = (r"`rebuild_indexes\.py` を実行", r"`doctor\.py` で、リンク切れがないことを確かめる")
        for text, reference, count, target, topics in (
            # 参照を書いた文書, 参照の文, 参照の数, 参照先の手順, 参照先に必要な記述（番号ごと）
            (
                close + cancel,
                r"競合した場合[はも]、(?:`aico-ticket-close` の)?「2\. 統合ブランチ側」の手順 (\d) のとおり解消する",
                4,
                integrate,
                (conflict,),
            ),
            (close, r"手順 (\d)（競合の解消）", 1, integrate, (conflict,)),
            (close, r"ただし、手順 (\d) は、`pr-only` で", 1, integrate, (conflict,)),
            (close, r"。手順 (\d) は `pr-only` でも行う）", 1, integrate, (conflict,)),
            (close, r"（手順 (\d)・(\d) は行わない）", 1, integrate, after),
            (close, r"手順 (\d)・(\d)（一覧の再生成と、リンクの確認）", 1, integrate, after),
            (close, r"一覧の鮮度の警告とリンク切れは、この後の手順 (\d)・(\d) で直す", 1, integrate, after),
            (
                cancel,
                r"「1\. 作業ブランチ側（クロージング準備）」の手順 (\d) と同じく、最新の統合ブランチを取り込み",
                1,
                prepare,
                (r"PR / MR を出す前に、最新の統合ブランチを作業ブランチへ取り込み",),
            ),
            (
                cancel,
                r"一覧の鮮度の警告は、手順 (\d) で直す",
                1,
                steps(cancel, "### 2. 統合ブランチ側（反映後の確認と一覧再生成、`local-update` のみ）"),
                (r"`rebuild_indexes\.py` を実行",),
            ),
            (archive, r"手順 (\d) からやり直す", 1, steps(archive, "## 手順"), (r"^アーカイブを実行するブランチを最新にする",)),
        ):
            found = [m.groups() for m in re.finditer(reference, text)]
            with self.subTest(reference=reference):
                self.assertEqual(len(found), count)
                for numbers in found:
                    for number, topic in zip(numbers, topics, strict=True):
                        self.assertRegex(target.get(number, ""), topic, f"手順 {number}")

    def test_runbook_completion_table_matches_spec(self) -> None:
        """完了条件の結果と status の対応が、スキルと仕様書で同じであること。"""
        table = _table_rows(
            _section(self.skills["aico-runbook-run"], "### 完了条件の結果と `status`"), "完了条件の結果"
        )
        self.assertEqual(
            table,
            {  # status, 実施記録に書くこと
                "すべて満たした": ("`done`", "検証した結果"),
                "満たしていないが、続きを行う": ("`in-progress` のまま", "次に行うこと"),
                "満たしておらず、続きを行わない": ("`cancelled`", "打ち切る理由と、引き継ぎ先（ある場合）"),
                "満たしていないが、人間が受け入れて終える": ("`done`", "受け入れた判断と理由"),
            },
        )
        workflow = (REPO_ROOT / SPEC_WORKFLOW).read_text(encoding="utf-8")
        self.assertEqual(_table_rows(_section(workflow, "### 1.5. Runbook実施記録の完了"), "完了条件の結果"), table)

    def test_ticket_close_states_unmet_ac_partial_close_and_rework_steps(self) -> None:
        close = self.skills["aico-ticket-close"]
        prepare = "### 1. 作業ブランチ側（クロージング準備）"
        self._assert_patterns(
            _section(close, prepare),
            {
                "未達成の AC の扱い": (
                    r"未達成の AC の扱い：未達成の AC を残したまま完了にせず",
                    r"人間が合意し、外した AC と後続チケットへのリンクを DoD へ記録した場合だけ",
                ),
                "pr-only の統合方法": (r"`pr-only` では PR/MR だけを案内し、ローカルマージは案内しない",),
            },
            "aico-ticket-close（クロージング準備）",
        )
        self._assert_in_order(
            _section(close, "### 3. 途中で区切って閉じる場合"),
            "外す AC を人間と合意する",
            "`aico-create-ticket` で後続チケットを起票",
            "**`local-update`**",
            "コミットしてから、統合ブランチへ切り替えて起票",
            "統合ブランチを取り込む",
            "**`pr-only`**",
            "同じ作業ブランチで起票",
            "**既存の起票済みチケットへ引き継ぐ場合（両方の統合ポリシーに共通）**",
            "新規起票は省略し、本チケット側へ引き継ぎ先のリンクだけを記録する（作業ブランチ上で引き継ぎ先チケットの記録は編集しない）",
            "0 件にする",
            "`re-reviewing` へ更新する",
            "`closing / working` へ更新する",
            "`phase_status` を変えずに",
            "「後続チケットへ引き継いだ AC」の項目",
            "引き継ぎ先を書き添える",
            "「1. 作業ブランチ側（クロージング準備）」",
        )
        self._assert_in_order(
            _section(close, "### 4. 完了後に PR / MR で修正を求められた場合"),
            "`pr-only` に加え、`local-update` で作業ブランチを PR / MR 統合する場合の統合前修正にも適用する",
            "`status: done` のまま直してよい",
            "（`pr-only`・`local-update` のどちらでも行う）",
            "--set status=in-progress --set phase=closing --set phase_status=working --force",
            "`aico-review` の人間レビュー指摘の記録モード",
            "`aico-review-fix`",
            "`aico-review-recheck`",
            "「1. 作業ブランチ側（クロージング準備）」",
            "（`local-update` では、PR / MR 統合後に「2. 統合ブランチ側」へ進む）",
        )
        self._assert_in_order(
            _section(close, "## 前提条件"),
            "次の場合は例外とする",
            "クロージング中のレビューを終えた場合",
            "途中で区切って閉じる場合",
            "完了後に PR / MR で修正を求められた場合（`pr-only` および `local-update` で PR / MR 統合する場合の統合前）：`status: done` から開始する",
        )

    def test_pr_only_start_split_and_discard_rules_are_stated(self) -> None:
        self._assert_in_order(
            _section(self.skills["aico-ticket-start"], "## 前提条件"),
            "`pr-only` で",
            "**1 PR 完結で起票済みの場合**",
            "最新の統合ブランチに対象チケットの記録がなく",
            "切り替えた先に対象チケットの記録がある",
            "起票をコミットしていなくても",
            "そのブランチへ切り替えて着手する",
            "**それ以外の場合**：起票が統合済み",
            "起票に使った作業ブランチが残っている場合は",
            "PR / MR での統合を案内し、統合された後に着手する",
        )
        split = [
            (line, context)
            for _, line, context in _iter_lines_with_context(_section(self.skills["aico-ticket-plan"], "## 手順"))
            if re.search(r"1 回でレビューできる大きさ|分割に合意した分は AC から外し", line)
        ]
        self.assertEqual(len(split), 2, split)
        for line, context in split:
            with self.subTest(plan=line.strip()[:30]):
                self.assertIn("`pr-only`", context)
        cancel = self.skills["aico-ticket-cancel"]
        self._assert_in_order(
            _section(cancel, "### 1. 中止確定"),
            "`pr-only` で未着手かつ未統合の場合",
            "人間が合意すれば",
            "破棄してよい",
            "- チケットフォルダ",
            "`followups`",
            "リモートのブランチ",
        )
        self.assertRegex(
            _section(cancel, "## 完了条件と状態更新"), r"`pr-only` で記録を残さず破棄した場合は、.*作業ツリーに残っていない"
        )

        template = REPO_ROOT / "template" / "management" / "templates" / "ticket-index.md"
        actions = [
            ln for ln in _section(template.read_text(encoding="utf-8"), "## 現在地").splitlines() if "次に取る行動" in ln
        ]
        self.assertEqual(len(actions), 1, actions)
        self.assertIn("`aico-ticket-start` で着手する", actions[0])

    def test_pr_only_guide_page_is_linked_and_covers_required_topics(self) -> None:
        """PR 型のガイドページの検査。manual との一致・リンク切れは TestUserGuideSyncAndQuality で検査する。"""
        guide_dir = REPO_ROOT / "docs" / "04.user-guide"
        page = "06.pr-only-workflow.md"
        text = (guide_dir / page).read_text(encoding="utf-8")

        def links(path: Path) -> list[str]:
            return [lk.path_part for lk in extract_relative_links(path.read_text(encoding="utf-8"))]

        for name in ("index.md", "01.getting-started.md", "02.tutorial.md", "03.cheatsheet.md", "04.user-guide.md"):
            with self.subTest(link_from=name):
                self.assertIn(page, links(guide_dir / name))
        self.assertIn(f"docs/04.user-guide/{page}", links(REPO_ROOT / "README.md"))
        self.assertIn("04.user-guide.md", links(guide_dir / page))

        self._assert_patterns(
            text,
            {
                "統合ポリシーの選び方": (r"^## .*統合ポリシーの選び方", r"`local-update`", r"`pr-only`"),
                "pr-only での導入": (r"^## .*導入", r"--integration-policy pr-only"),
                "ブランチの使い分けと名前": (r"\*\*作業ブランチ\*\*", r"\*\*管理用ブランチ\*\*", r"\{id\}", r"git branch -m"),
                "1 PR 完結": (r"^#+ .*1 PR 完結",),
                "起票のみの先行マージ": (r"^#+ .*起票(?:だけ|のみ)", r"先行マージ"),
                "親子チケット": (r"^#+ .*親子チケット",),
                "議事録・ADR・Runbook": (r"^#+ .*議事録・ADR・Runbook",),
                "作業中に生じた ADR と後続チケット": (r"^#+ .*作業中.*ADR.*後続チケット",),
                "区切って閉じる場合": (r"^#+ .*区切って閉じる",),
                "完了後の修正": (r"^#+ .*修正を求められた", r"--force|`aico-ticket-close`|/aico-ticket-close"),
                "中止": (r"^#+ .*中止",),
                "update": (r"^#+ .*AIco を更新", r"tools/aico update"),
                "相互の切替手順": (r"^#+ .*統合ポリシーを切り替える", r"--integration-policy local-update"),
                "参照を片側だけ外す場合の制約": (r"^#+ .*参照を外す", r"片側"),
                "別の作業が混ざったときの対処（変更ファイルの更新を含む）": (
                    r"^\| PR / MR に、別のチケットの記録や成果物が入っている \|.*update_changed_files",
                ),
                "変更ファイルに別の作業のファイルが載ったときの対処": (
                    r"^\| .*変更していないファイルが載っている \|.*git fetch origin main:main.*update_changed_files",
                ),
            },
            page,
        )
        self._assert_patterns(
            (guide_dir / "01.getting-started.md").read_text(encoding="utf-8"),
            {
                "統合ポリシーの質問とコマンド例": (r"統合ポリシー", r"--integration-policy"),
                "pr-only で始める場合の管理用ブランチ": (r"`pr-only`", r"管理用ブランチ"),
                "統合ブランチが master などの場合の既定値": (r"`master`",),
            },
            "01.getting-started.md",
        )
        self._assert_patterns(
            (guide_dir / "03.cheatsheet.md").read_text(encoding="utf-8"),
            {"PR 型の場合": (r"`pr-only`", r"管理用ブランチ")},
            "03.cheatsheet.md",
        )
        self._assert_patterns(
            (guide_dir / "04.user-guide.md").read_text(encoding="utf-8"),
            {
                "PR 型の場合": (r"`pr-only`", r"管理用ブランチ"),
                "途中で区切って閉じる手順": (r"^#+ .*区切って閉じる",),
                "未達成の AC の引き継ぎ": (r"後続チケット", r"未達成の AC"),
                "FAQ Q8 からの案内": (r"^### Q8(?:(?!\n#)[\s\S])*後続チケット",),
            },
            "04.user-guide.md",
        )

    def test_procedure_gap_guidance_is_stated(self) -> None:
        """21 件（#1〜#21）の手順・案内補完が、対象スキル・AGENTS.md・仕様書・ガイドから抜け落ちていないこと。"""
        docs = dict(self.skills)
        for rel in (
            AGENTS_MD,
            SPEC_WORKFLOW,
            SPEC_BRANCHING,
            SPEC_SKILLS,
            SPEC_SCRIPTS,
            GUIDE_TUTORIAL,
            GUIDE_COMMON,
            GUIDE_PR_ONLY,
        ):
            docs[rel] = (REPO_ROOT / rel).read_text(encoding="utf-8")

        checks: dict[str, list[tuple[str, str, str]]] = {
            "#1（local-update PR/MR 統合後の最新化→再生成→push 理由）": [
                ("aico-ticket-close", "### 2. 統合ブランチ側（統合と一覧再生成、`local-update` のみ。手順 1 は `pr-only` でも行う）", r"最新にしないと、一覧が変わらないまま終了する"),
                (SPEC_BRANCHING, "### 3.1. 直接コミット型（`local-update`）", r"最新にしないと、一覧が変わらないまま終了する"),
                (GUIDE_TUTORIAL, "## Step 7：クローズして統合ブランチへ取り込む", r"最新にしないと、一覧が更新されません"),
                (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"最新にしないと、一覧が更新されません"),
            ],
            "#2（区切りクローズ時の既起票引き継ぎ）": [
                ("aico-ticket-close", "### 3. 途中で区切って閉じる場合", r"作業ブランチ上で引き継ぎ先チケットの記録は編集しない"),
                (SPEC_BRANCHING, "### 3.3. 途中で区切って閉じる場合（両方の統合ポリシーに共通）", r"作業ブランチ上で引き継ぎ先チケットの記録は編集しない"),
                (GUIDE_COMMON, "### 手順", r"作業ブランチ上で引き継ぎ先チケットの記録は編集しません"),
            ],
            "#3（完了後 PR/MR 統合前修正の local-update 拡張と共通節）": [
                ("aico-ticket-close", "## 前提条件", r"完了後に PR / MR で修正を求められた場合（`pr-only` および `local-update` で PR / MR 統合する場合の統合前）"),
                (SPEC_BRANCHING, "### 3.1. 直接コミット型（`local-update`）", r"作業ブランチを PR / MR で統合する場合に完了確定後・統合前に修正を求められたときは、第3\.4節に従って対応する"),
                (SPEC_BRANCHING, "#### 基本形（1 PR 完結）", r"完了後に PR / MR で修正を求められた場合は第3\.4節に従う"),
                (SPEC_SKILLS, "#### チケット", r"完了後に修正を求められた場合（`pr-only` および `local-update` の統合前）"),
            ],
            "#4（local-update 未着手・未コミット起票破棄の復元対象・手順）": [
                ("aico-ticket-cancel", "### 1. 中止確定", r"復元対象\*\*：未追跡のチケットフォルダ、`--followup-from` で追記された Runbook 実施記録の `followups` と `updated`、`--parent`・`--discussion`・`--adr` で双方向書き戻しされた相手側の既存記録（frontmatter と議事録・ADR の `updated` が変わり、親チケットの `updated` のみ不変）、および一覧ファイル"),
                ("aico-ticket-cancel", "### 1. 中止確定", r"① 未追跡のチケットフォルダを削除し、② `git diff` で他作業の未コミット変更が混在していないかを確かめ、③ 混在がなければ `git checkout -- <パス>` 等で追跡済みの相手側記録・`followups`・一覧ファイルを復元する（他作業の未コミット変更がある場合は、該当追記と `updated` だけを手動で元に戻し、「2\. 統合ブランチ側」の手順 2 の一覧再生成コマンドのみを実行して、他作業の未コミット変更を含めてコミットしない）"),
                ("aico-ticket-cancel", "## 完了条件と状態更新", r"`local-update` で未着手かつ未コミットの起票を破棄した場合は、未追跡のチケットフォルダ・相手側記録への書き戻し・`followups`・一覧ファイルの変更がいずれも作業ツリーに残っていないこと（`git status` で確認する）"),
                (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"未追跡フォルダを削除し、`git diff` で他作業の未コミット変更が混在しないことを確認したうえで、Runbook 実施記録の `followups` と `updated`・`--parent` / `--discussion` / `--adr` の相手側書き戻し［議事録・ADR の `updated` を含み、親チケットの `updated` のみ不変］・一覧ファイルを `git checkout -- <パス>` 等で復元する。混在時は該当追記と `updated` のみ手動で戻し、他作業の未コミット変更を含めてコミットせず一覧再生成のみ実行する"),
            ],
            "#5（分岐点復元理由・取り込み済み注意・local-update 記録のみ取り込み）": [
                ("aico-ticket-cancel", "### 1. 中止確定", r"最新の統合ブランチではなく分岐した時点へ戻すため `git merge-base <統合ブランチ> HEAD`"),
                ("aico-ticket-cancel", "### 1. 中止確定", r"統合ブランチを取り込み済みの場合は分岐点が取り込み時点へ移るため注意する"),
                (SPEC_BRANCHING, "#### 中止", r"最新の統合ブランチではなく分岐した時点へ戻すため `git merge-base <統合ブランチ> HEAD`.*統合ブランチを取り込み済みの場合は分岐点が取り込み時点へ移るため注意する"),
                (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"統合ブランチ取り込み済み時は注意"),
                (GUIDE_PR_ONLY, "## 7. チケットを中止する", r"成果物の変更を取り消してから、チケットの記録だけを統合します。未達成の AC や `plan\.md` の未完了ステップは `\[ \]` のまま残し"),
            ],
            "#6（記録のみ取り込みコミット後の変更ファイル更新条件・対比・順序）": [
                ("aico-ticket-cancel", "### 1. 中止確定", r"一部成果物を残す場合は、統合前に作業ブランチ側で `update_changed_files\.py` を実行して `## 変更ファイル` を残した成果物に合わせる"),
                ("aico-ticket-cancel", "### 2. 統合ブランチ側（反映後の確認と一覧再生成、`local-update` のみ）", r"(?m)^\*\*`## 変更ファイル` の更新（成果物を残さず記録のみ取り込んでコミットした場合のみ）\*\*：`doctor\.py` の検出有無にかかわらず、取り込みをコミットした後、手順 2 の前に、他作業の未コミット変更・未追跡ファイルがないクリーンな作業ツリー（または `--committed-only` 指定）で `update_changed_files\.py --ticket <チケットID> --json` を実行し.*一部成果物を残す場合は、統合前に作業ブランチ側で更新する"),
                (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"一部成果物を残す場合は統合前に作業ブランチ側で `update_changed_files\.py` を更新し"),
                (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"`doctor\.py` の検出有無にかかわらず、一覧再生成の前に"),
                (SPEC_SCRIPTS, "### 4.3. 状態・記録・一覧更新スクリプト", r"`local-update` の `aico-ticket-cancel` で成果物を残さず記録のみを統合ブランチへ取り込んでコミットした後にも"),
            ],
            "#7（pr-only 管理用ブランチの統合済み確認と作り直し）": [
                ("aico-discuss", "## 前提条件", r"PR / MR 一覧や最新化した統合ブランチの記録で確かめる（統合済みなら使い回さず、最新の統合ブランチから作り直す）"),
                (GUIDE_PR_ONLY, "### 議事録・ADR・Runbook は管理用ブランチで作る", r"統合済みなら使い回さず最新の統合ブランチから作り直します"),
            ],
            "#8（pr-only 統合済み記録への後から議事録紐付け）": [
                ("aico-discuss", "## 手順", r"`update_frontmatter\.py --file <議事録のパス> --add tickets=<チケットID> --json`（ADR は `--add adrs=<ADR_ID>`）と本文の相対リンクを記録する"),
                (GUIDE_PR_ONLY, "### 未統合の記録を参照する場合は、同じブランチで作る", r"`tools/aico update_frontmatter --file management/02\.discussions/<議事録>\.md --add tickets=<チケットID>`（ADR は `--add adrs=<ADR_ID>`）と本文の相対リンクを記録します"),
            ],
            "#9（aico-ticket-status からの完了後 PR/MR 修正手順案内）": [
                ("aico-ticket-status", "## 手順", r"3\. [\s\S]*`pr-only` では、PR / MR の統合待ち[\s\S]*なお、完了後に統合前の PR / MR で修正を求められた場合は、`aico-ticket-close` の「4\. 完了後に PR / MR で修正を求められた場合」へ進む"),
                ("aico-ticket-status", "## 手順", r"4\. [\s\S]*`pr-only` で完了・中止済みのチケット[\s\S]*（完了後に統合前の PR / MR で修正を求められた場合は、`aico-ticket-close` の「4\. 完了後に PR / MR で修正を求められた場合」へ進む）"),
                (SPEC_SKILLS, "### 2.2. `aico-ticket-status` による推奨次スキルの決定表", r"完了後に統合前の PR / MR で修正を求められた場合は、`aico-ticket-close` の修正対応手順［`04`章3\.4節］へ進む"),
                (GUIDE_PR_ONLY, "### PR / MR で修正を求められたとき", r"`/aico-ticket-status` からも、統合前 PR / MR で修正を求められた場合はこの手順へ進むよう案内されます"),
            ],
            "#10（aico-ticket-implement 途中コミット目安の 2 分岐）": [
                ("aico-ticket-implement", "## 手順", r"途中でのコミットは必須とせず、クロージングでまとめてコミットしてよい。区切りのよい検証後にコミットする場合は検証を終えてから人間の了承を得て行い、別作業へ移る場合は `AGENTS\.md` に従う（検証途中でも人間の了承を得てコミット可）"),
                (SPEC_SKILLS, "#### `aico-ticket-implement`", r"途中でのコミットは必須とせず、クロージングでまとめてコミットしてよい。区切りのよい検証後にコミットする場合は検証を終えてから人間の了承を得て行い、別作業へ移る場合は `AGENTS\.md` に従う（検証途中でも人間の了承を得てコミット可）"),
            ],
            "#11（pr-only 作成済み ADR 先行統合の安全順序）": [
                ("aico-create-adr", "## 前提条件", r"作業中の ADR を先に統合する場合"),
                ("aico-create-adr", "### 作業中の ADR を先に統合する場合（`pr-only`）", r"その ADR も含めて作業ブランチへ一時コミット（または作業ツリー外へ退避）してから切り替える[\s\S]*`git checkout <作業ブランチ> -- <ADRパス>`[\s\S]*本文 `## 関連` にある未マージのチケット・議事録・同ブランチ作成の別 ADR への相対リンクを除去する[\s\S]*`--supersedes` をやり直す[\s\S]*`index\.md`・`plan\.md`・`notes/` に書かれた未統合 ADR への参照を除去してコミットする"),
                (SPEC_BRANCHING, "#### 共有記録・管理作業", r"その ADR も含めて作業ブランチへ一時コミット（または作業ツリー外へ退避）[\s\S]*`git checkout <作業ブランチ> -- <ADRパス>`[\s\S]*`--supersedes` をやり直す[\s\S]*`index\.md`・`plan\.md`・`notes/` に書かれた未統合 ADR への参照を除去してコミットする"),
                (SPEC_SKILLS, "#### `aico-create-adr`", r"管理用ブランチでの `doctor\.py` 確認を経て統合し、作業ブランチ側の ADR 本体・旧 ADR への `--supersedes` 変更戻し・参照除去を行ってから取り込む"),
                (GUIDE_PR_ONLY, "### 作業中の ADR を先に統合する", r"`plan\.md` へ後追い用の未完了ステップ[\s\S]*`git checkout <作業ブランチ> -- <ADRパス>`[\s\S]*`--supersedes` をやり直します[\s\S]*`index\.md`／`plan\.md`／`notes/` からの未統合 ADR 参照除去"),
            ],
            "#12（git diff <統合ブランチ>...HEAD の 3 点ドットと理由）": [
                ("aico-ticket-status", "## 手順", r"統合ブランチから分岐した後の差分（`git diff <統合ブランチ>\.\.\.HEAD`、未コミット差分も含む）.*`\.\.\.` を付けずに比べると、分岐後に他の作業で進んだ変更が混ざる"),
                ("aico-review", "## 入力", r"統合ブランチから分岐した後の差分（`git diff <統合ブランチ>\.\.\.HEAD` および未コミット差分。`\.\.\.` なしだと分岐後に進んだ他作業が混ざるため分岐後を比べる）"),
                (SPEC_WORKFLOW, "### 3.2. セッションリセットと再開時の実物照合手順", r"統合ブランチから分岐した後の `git diff <統合ブランチ>\.\.\.HEAD`（未コミット差分を含む"),
                (SPEC_SKILLS, "#### `aico-ticket-status`", r"統合ブランチから分岐した後の `git diff <統合ブランチ>\.\.\.HEAD`（未コミット差分も含む）"),
                (SPEC_SKILLS, "#### `aico-review`", r"統合ブランチから分岐した後の差分（`git diff <統合ブランチ>\.\.\.HEAD` および未コミット差分）"),
            ],
            "#13（統合完了後の任意ブランチ削除例 -d / -D）": [
                ("aico-ticket-close", "## 報告形式", r"merge 統合は `git branch -d <作業ブランチ>`、squash / rebase 統合は統合完了を確認したうえで `git branch -D <作業ブランチ>`"),
                ("aico-ticket-cancel", "## 報告形式", r"merge 統合は `git branch -d <ブランチ>`、squash / rebase 統合は統合完了を確認したうえで `git branch -D <ブランチ>`"),
                (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"squash / rebase 統合では `-d` が通らないことがあるため統合完了を確認したうえで `git branch -D <ブランチ名>`"),
                (GUIDE_PR_ONLY, "### Step 3：完了を確定して PR / MR を出す", r"squash / rebase 統合では `-d` が通らないことがあるため統合完了を確認したうえで `git branch -D <ブランチ名>`"),
            ],
            "#14（aico-archive 実行後のコミット・push / PR 統合手順）": [
                ("aico-archive", "## 手順", r"確認後に変更を統合ブランチへコミットし、必要に応じて push する"),
                ("aico-archive", "## 手順", r"`pr-only` では、変更をコミットした後、PR / MR を出す前に[\s\S]*問題がなければ PR / MR で統合する"),
                (SPEC_SKILLS, "#### `aico-archive`", r"`local-update` では、`doctor\.py` でリンク切れがないことを確認した後に統合ブランチへコミットし、必要に応じて push する"),
            ],
            "#15（local-update 既存記録への議事録後から関連付けコマンドと挙動）": [
                ("aico-discuss", "## 手順", r"```bash\n\s*uv run <管理ルート>/scripts/update_frontmatter\.py --file <議事録のパス> --add tickets=<チケットID> --json\n\s*```"),
                ("aico-discuss", "## 手順", r"スクリプトが相手側にも自動書き戻しする（チケットの `updated` は不変、ADR の `updated` は更新される）。本文の相対リンクは双方へ手動で追記する。作業中のチケットへ関連付けた後に作業ブランチの統合で競合した場合は、`aico-ticket-close` の手順で解消する"),
                (SPEC_SKILLS, "#### `aico-discuss`", r"update_frontmatter\.py --file <議事録のパス> --add tickets=<チケットID> --json.*自動書き戻しする（チケットの `updated` は不変、ADR は更新、本文リンクは手動追記、作業中チケットとの競合時は `aico-ticket-close` 参照）"),
            ],
            "#16（AGENTS.md 等での git log <統合ブランチ>..origin/<統合ブランチ>）": [
                (AGENTS_MD, "## 1. 基本原則とガードレール", r"`git log <統合ブランチ>\.\.origin/<統合ブランチ>` で確かめ、リモートだけにあるコミットがなければ、そのまま進める"),
                (SPEC_BRANCHING, "## 3. 起票から統合までの手順", r"`git log <統合ブランチ>\.\.origin/<統合ブランチ>` で確かめ、リモートだけにあるコミットがなければ、すでに最新のため、そのまま進めてよい"),
                (GUIDE_COMMON, "## 5. 並列運用と `git worktree` の実践（任意）", r"`git log main\.\.origin/main` でリモートだけにあるコミットがないか確かめ"),
            ],
            "#17（aico-archive 元フォルダへの新下位フォルダ取り残しの手動直し方）": [
                ("aico-archive", "## 手順", r"すでにある下位フォルダに加えたファイルは Git が競合として移動先を示すため、マージ時の競合解消で対応する"),
                ("aico-archive", "## 手順", r"未統合のブランチを確認するときやマージ直後に元の場所にフォルダが残っていないかを確認する"),
                ("aico-archive", "## 手順", r"対象記録の外を指す相対リンクにのみリンク先へ `\.\./` を 1 つ加えて補正し、同一記録内を指すリンクは変更しない"),
                (SPEC_SKILLS, "#### `aico-archive`", r"未統合ブランチ確認時やマージ直後に元フォルダが残存していないかを確認する"),
                (SPEC_SKILLS, "#### `aico-archive`", r"対象記録の外を指す相対リンクにのみリンク先へ `\.\./` を1つ加えて補正し、同一記録内を指すリンクは変更しない"),
            ],
            "#18（pr-only 中止時の取り込み前コミットと記録本文競合解消方針）": [
                ("aico-ticket-cancel", "### 1. 中止確定", r"取り込む前に中止記録と `## 変更ファイル` の更新をコミットしておく）。.*記録の本文（`## 親子チケット・関連` 等）が競合した場合は、統合ブランチ側の `archived/` 反映と作業ブランチ側の中止記述の両方を残して解消する"),
                (SPEC_BRANCHING, "#### 中止", r"取り込む前に中止記録と `## 変更ファイル` の更新をコミットしておく）。.*記録の本文（`## 親子チケット・関連` 等）が競合した場合は、統合ブランチ側の `archived/` 反映と作業ブランチ側の中止記述の両方を残して解消する"),
                (SPEC_SKILLS, "#### `aico-ticket-cancel`", r"取り込む前に中止記録と変更ファイルの更新をコミットしておく）。記録本文（`## 親子チケット・関連` 等）が競合した場合は、統合ブランチ側の `archived/` 反映と作業ブランチ側の中止記述の両方を残して解消する"),
            ],
            "#19（pr-only 取り込み時の成果物競合における仕様判断確認と --force 分岐・理由）": [
                ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"取り込みをコミットする前に更新すると、別の作業のファイルが `## 変更ファイル` に載る"),
                (SPEC_BRANCHING, "#### 基本形（1 PR 完結）", r"取り込みをコミットする前に更新すると、別の作業のファイルが `## 変更ファイル` に載る"),
                (SPEC_SKILLS, "#### `aico-ticket-close`", r"成果物が競合した場合は解消前に仕様判断を人間へ確認し、既存仕様内なら `status: done` のまま検証・更新、仕様・AC 変更時は `--force` で `closing / working` へ戻して `04`章3\.4節同様に接続する"),
                (GUIDE_PR_ONLY, "### Step 3：完了を確定して PR / MR を出す", r"解消する前に仕様判断を人間へ確認します"),
            ],
            "#20（未統合ブランチ自身の完了状態確認とリンク手動修正時の updated 不変）": [
                ("aico-archive", "## 手順", r"統合前であり、そのブランチ上のチケット自体が完了済み（`done` / `cancelled`）か作業中かを確かめる場合は、`git show <ブランチ>:<管理ルート>/04\.tickets/<チケットID>/index\.md`"),
                ("aico-archive", "## 手順", r"リンク切れの手動修正では `archive_record\.py` と同様に `updated` を変更しない"),
                ("aico-ticket-close", "### 1. 作業ブランチ側（クロージング準備）", r"リンク切れの手動修正では `archive_record\.py` と同様に `updated` を変更しない"),
                ("aico-ticket-close", "### 2. 統合ブランチ側（統合と一覧再生成、`local-update` のみ。手順 1 は `pr-only` でも行う）", r"リンク切れの手動修正では `archive_record\.py` と同様に `updated` を変更しない"),
                ("aico-ticket-cancel", "### 2. 統合ブランチ側（反映後の確認と一覧再生成、`local-update` のみ）", r"リンク切れの手動修正では `archive_record\.py` と同様に `updated` を変更しない"),
            ],
            "#21（local-update 統合ブランチ照会時の open 読み替え）": [
                ("aico-ticket-status", "## 手順", r"リモートがある場合は、先に `git fetch` する。そのうえで、`branch` に記録された作業ブランチの有無と記録を `git show <作業ブランチ>:<管理ルート>/04\.tickets/<チケットID>/index\.md` 等（または作業ブランチへ切り替えて `ticket_status\.py`）で確かめ、`status` が `done` / `cancelled` なら統合ブランチへのマージおよび一覧再生成、`in-progress` なら作業ブランチでの再開へ読み替える"),
                (SPEC_SKILLS, "### 2.2. `aico-ticket-status` による推奨次スキルの決定表", r"リモートがある場合は、先に `git fetch` する。そのうえで、`branch` に記録された作業ブランチの有無と記録を `git show <作業ブランチ>:<管理ルート>/04\.tickets/<チケットID>/index\.md` 等（または作業ブランチへ切り替えて `ticket_status\.py`）で確かめ、`done` / `cancelled` なら統合ブランチへのマージおよび一覧再生成、`in-progress` なら作業ブランチでの再開へ読み替える"),
                (GUIDE_COMMON, "### Q5：途中で別セッションや別ツールへ切り替えたいときは？", r"直接コミット型では、作業ブランチで進行・完了したチケットを統合ブランチから照会すると古い記録から未着手と表示されることがあるため、対応する作業ブランチの実態を確認してください"),
            ],
        }
        self.assertEqual(len(checks), 21)
        for gap, entries in checks.items():
            with self.subTest(gap=gap):
                for doc, heading, pattern in entries:
                    self.assertRegex(_section(docs[doc], heading), pattern, f"{gap}: {doc}「{heading}」")


if __name__ == "__main__":
    unittest.main()
