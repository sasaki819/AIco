"""Tests ensuring docs/04.user-guide/ and template/management/01.manual/ stay identical and self-contained."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

from tests.helpers import REPO_ROOT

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
    "index.md",
]
FORBIDDEN_TERMS = ("正本", "非侵襲")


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
        ):
            self.assertIn(expected, ga_lines)

    def test_optional_skills_single_source_and_rename_consistency(self) -> None:
        from _lib.frontmatter import parse_frontmatter
        from _lib.manifest import OPTIONAL_SKILLS

        core_dir = REPO_ROOT / "template" / ".agents" / "skills"
        opt_dir = REPO_ROOT / "template" / "management" / "templates" / "optional-skills"

        core_names = sorted(p.name for p in core_dir.iterdir() if p.is_dir())
        self.assertEqual(len(core_names), 15, core_names)
        self.assertNotIn("aico-markdown-write", core_names)
        for opt_name in OPTIONAL_SKILLS:
            self.assertNotIn(opt_name, core_names, f"Optional skill {opt_name} must not be duplicated in template/.agents/skills/")

        opt_files = sorted(p.stem for p in opt_dir.glob("*.md") if p.is_file())
        self.assertEqual(opt_files, sorted(OPTIONAL_SKILLS))
        for opt_name in OPTIONAL_SKILLS:
            opt_file = opt_dir / f"{opt_name}.md"
            self.assertEqual(check_utf8_lf(opt_file), [], f"UTF-8/LF issue in {opt_file}")
            text = opt_file.read_text(encoding="utf-8")
            for term in FORBIDDEN_TERMS:
                self.assertNotIn(term, text, f"Forbidden term {term!r} found in {opt_name}.md")
            fm, _ = parse_frontmatter(text)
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
            opt_dir / f"{name}.md"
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
        opt_skills = sorted((REPO_ROOT / "template" / "management" / "templates" / "optional-skills").glob("*.md"))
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


if __name__ == "__main__":
    unittest.main()
