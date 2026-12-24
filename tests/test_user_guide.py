"""Tests ensuring docs/04.user-guide/ and template/management/01.manual/ stay identical and self-contained."""

from __future__ import annotations

import os
import re
import sys
import unittest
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


if __name__ == "__main__":
    unittest.main()
