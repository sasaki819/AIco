"""Unit tests for template/management/scripts/_lib/ modules."""

from __future__ import annotations

import os
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import SCRIPTS_LIB_ROOT

if str(SCRIPTS_LIB_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_LIB_ROOT))

from _lib import (  # noqa: E402
    agents_sync,
    frontmatter,
    fs,
    indexes,
    markdown_links,
    markers,
    naming,
    validation,
)
from _lib.cli import AicoError  # noqa: E402


class TestNaming(unittest.TestCase):
    def test_slug_validation(self) -> None:
        for ok in ("a", "auth-flow", "v2-api-1", "01-test"):
            self.assertTrue(naming.is_valid_slug(ok), ok)
        for bad in ("", "Auth", "-lead", "trail-", "a--b", "a_b", "日本語", "a b"):
            self.assertFalse(naming.is_valid_slug(bad), bad)

    def test_title_validation(self) -> None:
        self.assertTrue(naming.is_valid_title("認証フロー設計"))
        self.assertFalse(naming.is_valid_title(""))
        self.assertFalse(naming.is_valid_title("   "))
        self.assertFalse(naming.is_valid_title("line1\nline2"))
        self.assertFalse(naming.is_valid_title("# heading"))
        self.assertFalse(naming.is_valid_title("tab\tchar"))

    def test_semver(self) -> None:
        self.assertEqual(naming.parse_semver("0.1.0"), (0, 1, 0))
        self.assertEqual(naming.parse_semver("10.2.3"), (10, 2, 3))
        self.assertEqual(naming.parse_semver("v0.1.0"), (0, 1, 0))
        self.assertIsNone(naming.parse_semver("0.1"))
        self.assertIsNone(naming.parse_semver("0.1.0-alpha"))


class TestFrontmatter(unittest.TestCase):
    def test_roundtrip_scalars_lists_nulls(self) -> None:
        data = {
            "id": "20261124-010000-ticket-auth-flow",
            "title": "認証: OAuth2 \"導入\" 検討",
            "status": "open",
            "parent": None,
            "children": [],
            "discussions": ["20261124-005000-discussion-kickoff"],
        }
        body = "# 認証\n\n本文です。\n"
        dumped = frontmatter.dump_frontmatter(data, body, list(data.keys()))
        parsed, parsed_body = frontmatter.parse_frontmatter(dumped)
        self.assertEqual(parsed, data)
        self.assertEqual(parsed_body, body)

    def test_block_list_parsing(self) -> None:
        text = "---\nid: test\nitems:\n  - one\n  - \"two: 2\"\n---\n\nBody\n"
        data, body = frontmatter.parse_frontmatter(text)
        self.assertEqual(data, {"id": "test", "items": ["one", "two: 2"]})
        self.assertEqual(body, "\nBody\n")

    def test_missing_frontmatter(self) -> None:
        data, body = frontmatter.parse_frontmatter("# Just a heading\n")
        self.assertIsNone(data)
        self.assertEqual(body, "# Just a heading\n")


class TestMarkers(unittest.TestCase):
    def test_multiple_unique_auto_markers(self) -> None:
        text = (
            "# Dashboard\n\n"
            "<!-- AICO:AUTO:BEGIN:summary -->\nold1\n<!-- AICO:AUTO:END:summary -->\n\n"
            "<!-- AICO:AUTO:BEGIN:active-tickets -->\nold2\n<!-- AICO:AUTO:END:active-tickets -->\n"
        )
        blocks, errs = markers.validate_markers(text)
        self.assertEqual(errs, [])
        self.assertEqual([b.label for b in blocks], ["summary", "active-tickets"])
        table = "| Col1 | Col2 |\n| :--- | :--- |\n| a | b |"
        updated = markers.replace_auto_block(text, "summary", table)
        updated = markers.replace_auto_block(updated, "active-tickets", "new2")
        self.assertIn("<!-- AICO:AUTO:BEGIN:summary -->\n\n| Col1 | Col2 |", updated)
        self.assertIn("| a | b |\n\n<!-- AICO:AUTO:END:summary -->", updated)
        self.assertIn("<!-- AICO:AUTO:BEGIN:active-tickets -->\n\nnew2\n\n<!-- AICO:AUTO:END:active-tickets -->", updated)
        # Idempotent on repeated replacement
        updated_again = markers.replace_auto_block(updated, "summary", table)
        self.assertEqual(updated_again, updated)

    def test_detects_duplicate_nested_unclosed_reversed(self) -> None:
        dup = (
            "<!-- AICO:AUTO:BEGIN:list -->\na\n<!-- AICO:AUTO:END:list -->\n"
            "<!-- AICO:AUTO:BEGIN:list -->\nb\n<!-- AICO:AUTO:END:list -->\n"
        )
        _, errs = markers.validate_markers(dup)
        self.assertTrue(any("重複" in e for e in errs))

        nested = (
            "<!-- AICO:AUTO:BEGIN:a -->\n"
            "<!-- AICO:AUTO:BEGIN:b -->\n"
            "<!-- AICO:AUTO:END:b -->\n"
            "<!-- AICO:AUTO:END:a -->\n"
        )
        _, errs2 = markers.validate_markers(nested)
        self.assertTrue(any("入れ子" in e for e in errs2))

        reversed_m = "<!-- AICO:END -->\n<!-- AICO:BEGIN -->\n"
        _, errs3 = markers.validate_markers(reversed_m)
        self.assertTrue(len(errs3) >= 1)

        unclosed = "<!-- AICO:BEGIN -->\nhello\n"
        _, errs4 = markers.validate_markers(unclosed)
        self.assertTrue(len(errs4) >= 1)


    def test_override_block_roundtrip_trim_idempotency_and_errors(self) -> None:
        base = "---\nname: aico-review\ndescription: test\n---\n\n# aico-review\n\nLine with break  \n"
        raw_override = "\n   \n  ## Project Rules  \n\n  - indented item  \n\n  Inline `<!-- AICO:OVERRIDE:BEGIN -->` mention\n\t\n"
        injected = markers.upsert_override_block(base, raw_override)

        expected = (
            base
            + "\n<!-- AICO:OVERRIDE:BEGIN -->\n\n"
            + "  ## Project Rules  \n\n  - indented item  \n\n  Inline `<!-- AICO:OVERRIDE:BEGIN -->` mention\n\n"
            + "<!-- AICO:OVERRIDE:END -->\n"
        )
        self.assertEqual(injected, expected)
        # Idempotent re-application
        self.assertEqual(markers.upsert_override_block(injected, raw_override), expected)
        # Replace with new body
        replaced = markers.upsert_override_block(injected, "## Updated\n\n- rule 2\n")
        self.assertIn("## Updated\n\n- rule 2", replaced)
        self.assertNotIn("Project Rules", replaced)
        # Clean removal via remove_override_block & whitespace-only upsert -> byte-identical to original base
        self.assertEqual(markers.remove_override_block(injected), base)
        self.assertEqual(markers.upsert_override_block(injected, "   \n\t\n"), base)
        self.assertEqual(markers.remove_override_block(base), base)

        # Forbidden marker lines (fence-agnostic line-leading only)
        self.assertEqual(markers.find_forbidden_marker_lines("text `<!-- AICO:BEGIN -->` ok\n"), [])
        fenced_forbidden = "```markdown\n  <!-- AICO:OVERRIDE:BEGIN -->\n```\n"
        self.assertEqual(markers.find_forbidden_marker_lines(fenced_forbidden), [2])
        with self.assertRaises(AicoError):
            markers.upsert_override_block(base, fenced_forbidden)

        # Marker corruption detection for AICO:OVERRIDE
        for broken in (
            base + "\n<!-- AICO:OVERRIDE:BEGIN -->\nhello\n",
            base + "\n<!-- AICO:OVERRIDE:END -->\n",
            base + "\n<!-- AICO:OVERRIDE:END -->\n<!-- AICO:OVERRIDE:BEGIN -->\n",
            base + "\n<!-- AICO:OVERRIDE:BEGIN -->\na\n<!-- AICO:OVERRIDE:END -->\n<!-- AICO:OVERRIDE:BEGIN -->\nb\n<!-- AICO:OVERRIDE:END -->\n",
            "<!-- AICO:BEGIN -->\n<!-- AICO:OVERRIDE:BEGIN -->\n<!-- AICO:OVERRIDE:END -->\n<!-- AICO:END -->\n",
            base + "\n<!-- AICO:OVERRIDE:BEGIN -->\na\n<!-- AICO:END -->\n",
            injected + "trailing text after end\n",
        ):
            _, errs = markers.validate_markers(broken)
            self.assertTrue(len(errs) >= 1, f"Expected marker error for: {broken!r}")
            with self.assertRaises(AicoError):
                markers.remove_override_block(broken)


class TestFs(unittest.TestCase):
    def test_utf8_lf_checks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            ok_f = p / "ok.md"
            ok_f.write_bytes("日本語\n".encode("utf-8"))
            self.assertEqual(fs.check_utf8_lf(ok_f), [])

            bom_f = p / "bom.md"
            bom_f.write_bytes(b"\xef\xbb\xbfhello\n")
            self.assertTrue(any("BOM" in e for e in fs.check_utf8_lf(bom_f)))

            crlf_f = p / "crlf.md"
            crlf_f.write_bytes(b"hello\r\nworld\r\n")
            self.assertTrue(any("CRLF" in e for e in fs.check_utf8_lf(crlf_f)))

    def test_atomic_write_idempotency_and_failure_safety(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "file.txt"
            self.assertTrue(fs.write_text_atomic(target, "v1\n"))
            mtime1 = target.stat().st_mtime_ns
            # Identical content skips write
            self.assertFalse(fs.write_text_atomic(target, "v1\n"))
            self.assertEqual(target.stat().st_mtime_ns, mtime1)

            # Simulated failure during os.replace leaves original intact and cleans up temp file
            with mock.patch("os.replace", side_effect=OSError("disk full")):
                with self.assertRaises(AicoError):
                    fs.write_text_atomic(target, "v2\n")
            self.assertEqual(target.read_text(encoding="utf-8"), "v1\n")
            leftovers = [x.name for x in Path(td).iterdir() if x.name.startswith(".aico-tmp-")]
            self.assertEqual(leftovers, [])


class TestMarkdownLinks(unittest.TestCase):
    def test_extract_links_ignores_code_and_external(self) -> None:
        md = (
            "# Title\n\n"
            "[ok](./other.md#sec)\n"
            "[ext](https://example.com)\n"
            "[anchor](#sec)\n"
            "`[inline](./ignored.md)`\n"
            "```markdown\n[fenced](./also-ignored.md)\n```\n"
        )
        links = markdown_links.extract_relative_links(md)
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].path_part, "./other.md")
        self.assertEqual(links[0].suffix, "#sec")

    def test_structure_warnings(self) -> None:
        md = "# H1\n\n# Duplicate H1\n\n#### Skipped H4\n\n```\nno lang\n```\n"
        warns = markdown_links.check_markdown_structure(md)
        self.assertTrue(any("H1" in w for w in warns))
        self.assertTrue(any("飛んで" in w for w in warns))
        self.assertTrue(any("言語識別子" in w for w in warns))

    def test_plan_link_rewrites_bidirectional(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            mgmt = Path(td) / "management"
            disc = mgmt / "02.discussions" / "d1.md"
            tkt = mgmt / "04.tickets" / "t1" / "index.md"
            disc.parent.mkdir(parents=True)
            tkt.parent.mkdir(parents=True)
            disc.write_text("# D1\n\nSee [ticket](../04.tickets/t1/index.md)\n", encoding="utf-8", newline="\n")
            tkt.write_text("# T1\n\nSee [disc](../../02.discussions/d1.md)\n", encoding="utf-8", newline="\n")

            new_tkt_dir = mgmt / "04.tickets" / "archived" / "t1"
            plans = markdown_links.plan_link_rewrites_for_move(mgmt, tkt.parent, new_tkt_dir)
            self.assertEqual(len(plans), 2)
            by_internal = {p.is_internal_to_moved: p for p in plans}
            self.assertIn("../04.tickets/archived/t1/index.md", by_internal[False].new_content)
            self.assertIn("../../../02.discussions/d1.md", by_internal[True].new_content)


class TestValidation(unittest.TestCase):
    def test_3axis_validation(self) -> None:
        self.assertEqual(validation.validate_ticket_3axis("open", "drafting", "working"), [])
        self.assertEqual(validation.validate_ticket_3axis("in-progress", "planning", "reviewing"), [])
        self.assertEqual(validation.validate_ticket_3axis("done", "closing", "done"), [])
        self.assertEqual(validation.validate_ticket_3axis("cancelled", "design", "fixing"), [])

        self.assertTrue(validation.validate_ticket_3axis("open", "planning", "working"))
        self.assertTrue(validation.validate_ticket_3axis("done", "implementation", "done"))
        self.assertTrue(validation.validate_ticket_3axis("in-progress", "closing", "done"))

    def test_transitions_and_force(self) -> None:
        old = {
            "id": "20261124-010000-ticket-a",
            "created": "2026-11-24 01:00:00",
            "status": "in-progress",
            "phase": "implementation",
            "phase_status": "working",
        }
        # Normal forward -> closing
        ok_next = {**old, "phase": "closing", "phase_status": "working"}
        self.assertEqual(validation.validate_transition("ticket", old, ok_next, force=False), [])

        # Backwards -> planning rejected without force, allowed with force
        back = {**old, "phase": "planning", "phase_status": "working"}
        self.assertTrue(validation.validate_transition("ticket", old, back, force=False))
        self.assertEqual(validation.validate_transition("ticket", old, back, force=True), [])

        # Immutable key rejected even with force
        bad_id = {**old, "id": "changed"}
        self.assertTrue(validation.validate_transition("ticket", old, bad_id, force=True))

        # Human review direct adopt: working -> fixing and reviewing -> fixing (no --force)
        to_fix = {**old, "phase_status": "fixing"}
        self.assertEqual(validation.validate_transition("ticket", old, to_fix, force=False), [])
        old_rev = {**old, "phase_status": "reviewing"}
        self.assertEqual(validation.validate_transition("ticket", old_rev, to_fix, force=False), [])

        # Multi-round in same phase: re-reviewing -> reviewing (no --force)
        old_rerev = {**old, "phase_status": "re-reviewing"}
        to_rev = {**old, "phase_status": "reviewing"}
        self.assertEqual(validation.validate_transition("ticket", old_rerev, to_rev, force=False), [])

        # Research-only skip: planning -> closing (no --force)
        old_plan = {**old, "phase": "planning", "phase_status": "working"}
        to_close = {**old, "phase": "closing", "phase_status": "working"}
        self.assertEqual(validation.validate_transition("ticket", old_plan, to_close, force=False), [])

        # Disallowed shortcut still rejected without force
        bad_jump = {**old, "phase_status": "re-reviewing"}
        self.assertTrue(validation.validate_transition("ticket", old, bad_jump, force=False))

    def test_determine_next_skill_table(self) -> None:
        t_open = {"status": "open", "phase": "drafting", "phase_status": "working"}
        self.assertEqual(
            validation.determine_next_skill(t_open, current_branch="develop", integration_branch="develop")[0],
            "aico-ticket-start",
        )
        t_plan = {"status": "in-progress", "phase": "planning", "phase_status": "working"}
        self.assertEqual(
            validation.determine_next_skill(t_plan, current_branch="feature/x", integration_branch="develop")[0],
            "aico-ticket-plan",
        )
        t_rev = {"status": "in-progress", "phase": "implementation", "phase_status": "reviewing"}
        self.assertEqual(
            validation.determine_next_skill(t_rev, current_branch="feature/x", integration_branch="develop")[0],
            "aico-review",
        )
        t_done = {"status": "done", "phase": "closing", "phase_status": "done"}
        # On feature branch -> aico-ticket-close (post-merge step remaining)
        self.assertEqual(
            validation.determine_next_skill(t_done, current_branch="feature/x", integration_branch="develop")[0],
            "aico-ticket-close",
        )
        # On integration branch but unreflected -> aico-ticket-close
        self.assertEqual(
            validation.determine_next_skill(
                t_done, current_branch="develop", integration_branch="develop", index_reflected=False
            )[0],
            "aico-ticket-close",
        )
        # On integration branch and reflected -> none
        self.assertEqual(
            validation.determine_next_skill(
                t_done, current_branch="develop", integration_branch="develop", index_reflected=True
            )[0],
            "none",
        )


class TestAgentsSyncRenderers(unittest.TestCase):
    def test_codex_toml_valid_with_and_without_model_effort(self) -> None:
        toml1 = agents_sync._render_codex_worker_toml(
            "worker-high", "高精度ワーカー", "本文テスト\n\"quoted\"\n", "", ""
        )
        parsed1 = tomllib.loads(toml1)
        self.assertEqual(parsed1["name"], "worker-high")
        self.assertNotIn("model", parsed1)
        self.assertNotIn("model_reasoning_effort", parsed1)

        toml2 = agents_sync._render_codex_worker_toml(
            "worker-high", "高精度ワーカー", "本文テスト\n", "gpt-5.3-codex", "high"
        )
        parsed2 = tomllib.loads(toml2)
        self.assertEqual(parsed2["model"], "gpt-5.3-codex")
        self.assertEqual(parsed2["model_reasoning_effort"], "high")

    def test_worker_adapters_antigravity_and_copilot_spec(self) -> None:
        from _lib.agents_sync import ANTIGRAVITY_WORKER_TOOLS, _render_markdown_worker
        from _lib.frontmatter import parse_frontmatter
        from _lib.manifest import EFFORT_SUPPORTED_TOOLS, validate_manifest

        self.assertEqual(EFFORT_SUPPORTED_TOOLS, ("claude", "codex", "copilot"))
        self.assertNotIn("antigravity", EFFORT_SUPPORTED_TOOLS)
        self.assertEqual(
            ANTIGRAVITY_WORKER_TOOLS,
            ("read_file", "edit_file", "write_file", "run_command", "manage_task", "search_web"),
        )

        # Antigravity omits effort even if provided, sets subagent/mainAgent/tools
        ag_md = _render_markdown_worker(
            "worker-high",
            "desc",
            "# body\n",
            "pro",
            "high",
            effort_key=None,
            extra_fields={"subagent": True, "mainAgent": False, "tools": list(ANTIGRAVITY_WORKER_TOOLS)},
        )
        self.assertIn("model: pro", ag_md)
        self.assertNotIn("effort:", ag_md)
        self.assertIn("subagent: true", ag_md)
        self.assertIn("mainAgent: false", ag_md)
        for tool_name in ANTIGRAVITY_WORKER_TOOLS:
            self.assertIn(f"  - {tool_name}", ag_md)
        ag_fm, _ = parse_frontmatter(ag_md)
        assert ag_fm is not None
        self.assertEqual(list(ag_fm.keys()), ["name", "description", "model", "subagent", "mainAgent", "tools"])
        self.assertEqual(ag_fm["tools"], list(ANTIGRAVITY_WORKER_TOOLS))

        # Antigravity safely omits model when empty while keeping subagent/mainAgent/tools
        ag_empty = _render_markdown_worker(
            "worker-low",
            "desc",
            "# body\n",
            "",
            "",
            effort_key=None,
            extra_fields={"subagent": True, "mainAgent": False, "tools": list(ANTIGRAVITY_WORKER_TOOLS)},
        )
        self.assertNotIn("\nmodel:", ag_empty)
        self.assertIn("subagent: true", ag_empty)
        self.assertIn("mainAgent: false", ag_empty)
        ag_empty_fm, _ = parse_frontmatter(ag_empty)
        assert ag_empty_fm is not None
        self.assertEqual(list(ag_empty_fm.keys()), ["name", "description", "subagent", "mainAgent", "tools"])
        self.assertEqual(ag_empty_fm["tools"], list(ANTIGRAVITY_WORKER_TOOLS))

        # Direct plan_sync verification for Antigravity key order and non-empty / empty model
        from _lib.manifest import AicoContext

        with tempfile.TemporaryDirectory() as tmp:
            repo_dir = Path(tmp)
            mgmt_dir = repo_dir / "management"
            tpl_dir = mgmt_dir / "templates" / "workers"
            tpl_dir.mkdir(parents=True, exist_ok=True)
            for lvl in ("high", "middle", "low"):
                (tpl_dir / f"worker-{lvl}.md").write_text(
                    f"---\nname: worker-{lvl}\ndescription: desc {lvl}\n---\n\n# worker-{lvl}\n",
                    encoding="utf-8",
                    newline="\n",
                )
            ctx = AicoContext(
                repo_root=repo_dir,
                management_root=mgmt_dir,
                manifest_path=mgmt_dir / "aico-manifest.json",
                manifest={
                    "tools": ["antigravity"],
                    "worker_models": {
                        "antigravity": {
                            "high": {"model": "pro", "effort": ""},
                            "middle": {"model": "flash", "effort": ""},
                            "low": {"model": "", "effort": ""},
                        }
                    },
                },
            )
            sync_plan = agents_sync.plan_sync(ctx, only="workers")
            written_by_rel = {p.relative_to(repo_dir).as_posix(): content for p, content in sync_plan.writes}
            high_fm, _ = parse_frontmatter(written_by_rel[".agents/agents/worker-high.md"])
            assert high_fm is not None
            self.assertEqual(list(high_fm.keys()), ["name", "description", "model", "subagent", "mainAgent", "tools"])
            self.assertEqual(high_fm["model"], "pro")
            self.assertEqual(high_fm["subagent"], "true")
            self.assertEqual(high_fm["mainAgent"], "false")
            self.assertIn("subagent: true\n", written_by_rel[".agents/agents/worker-high.md"])
            self.assertIn("mainAgent: false\n", written_by_rel[".agents/agents/worker-high.md"])
            self.assertEqual(high_fm["tools"], list(ANTIGRAVITY_WORKER_TOOLS))

            low_fm, _ = parse_frontmatter(written_by_rel[".agents/agents/worker-low.md"])
            assert low_fm is not None
            self.assertEqual(list(low_fm.keys()), ["name", "description", "subagent", "mainAgent", "tools"])
            self.assertNotIn("model", low_fm)
            self.assertNotIn("effort", low_fm)
            self.assertEqual(low_fm["tools"], list(ANTIGRAVITY_WORKER_TOOLS))

        # Copilot uses reasoning-effort instead of effort and omits Antigravity-only fields
        cp_md = _render_markdown_worker(
            "worker-middle", "desc", "# body\n", "claude-opus-5.5", "medium", effort_key="reasoning-effort"
        )
        self.assertIn("model: claude-opus-5.5", cp_md)
        self.assertIn("reasoning-effort: medium", cp_md)
        self.assertNotIn("\neffort:", cp_md)
        self.assertNotIn("subagent:", cp_md)
        self.assertNotIn("mainAgent:", cp_md)

        # validate_manifest produces 0 warnings when antigravity effort == "" and others set
        manifest = {
            "schema_version": 1,
            "aico_version": "0.1.0",
            "source_repository": "",
            "management_root": "management",
            "integration_branch": "main",
            "tools": ["claude", "codex", "antigravity", "copilot"],
            "worker_models": {
                "claude": {
                    "high": {"model": "opus", "effort": "high"},
                    "middle": {"model": "sonnet", "effort": "high"},
                    "low": {"model": "haiku", "effort": "high"},
                },
                "codex": {
                    "high": {"model": "gpt-6.2-astra", "effort": "high"},
                    "middle": {"model": "gpt-6.2-sol", "effort": "medium"},
                    "low": {"model": "gpt-6.2-sol", "effort": "low"},
                },
                "antigravity": {
                    "high": {"model": "pro", "effort": ""},
                    "middle": {"model": "flash", "effort": ""},
                    "low": {"model": "flash_lite", "effort": ""},
                },
                "copilot": {
                    "high": {"model": "gemini-4-neon", "effort": "high"},
                    "middle": {"model": "claude-opus-5.5", "effort": "medium"},
                    "low": {"model": "gpt-6.2-sol", "effort": "low"},
                },
            },
        }
        errs, warns = validate_manifest(manifest)
        self.assertEqual(errs, [])
        self.assertEqual(warns, [])

        # Optional pr_template backward compatibility (omitted / empty / valid / invalid)
        self.assertNotIn("pr_template", manifest)
        manifest_empty = {**manifest, "pr_template": ""}
        self.assertEqual(validate_manifest(manifest_empty), ([], []))
        manifest_ok = {**manifest, "pr_template": ".github/pull_request_template.md"}
        self.assertEqual(validate_manifest(manifest_ok), ([], []))
        for bad_pt in ("/etc/passwd", "../escape.md", "C:/abs.md", "dir/", 123):
            bad_m = {**manifest, "pr_template": bad_pt}
            b_errs, _ = validate_manifest(bad_m)
            self.assertTrue(b_errs, f"Expected error for pr_template={bad_pt!r}")

    def test_optional_skills_validation_and_resolution(self) -> None:
        from _lib.cli import AicoError
        from _lib.manifest import OPTIONAL_SKILLS, resolve_optional_skills, validate_manifest

        base_manifest = {
            "schema_version": 1,
            "aico_version": "0.2.2",
            "source_repository": "",
            "management_root": "management",
            "integration_branch": "main",
            "tools": ["claude"],
            "worker_models": {
                t: {lvl: {"model": "m", "effort": "low"} for lvl in ("high", "middle", "low")}
                for t in ("claude", "codex", "antigravity", "copilot")
            },
        }
        # Missing optional_skills key is backward-compatible -> all True
        errs, _ = validate_manifest(base_manifest)
        self.assertEqual(errs, [])
        self.assertEqual(resolve_optional_skills(base_manifest), {k: True for k in OPTIONAL_SKILLS})

        # Partial optional_skills with False -> missing keys default to True
        partial = dict(base_manifest, optional_skills={"aico-write-markdown": False, "aico-ticket-pr": False})
        errs, _ = validate_manifest(partial)
        self.assertEqual(errs, [])
        resolved = resolve_optional_skills(partial)
        self.assertFalse(resolved["aico-write-markdown"])
        self.assertFalse(resolved["aico-ticket-pr"])
        self.assertTrue(resolved["aico-archive"])
        self.assertTrue(resolved["aico-feedback"])

        # Unknown skill name -> ERROR
        bad_key = dict(base_manifest, optional_skills={"aico-unknown": False})
        errs, _ = validate_manifest(bad_key)
        self.assertTrue(any("未知のスキル名" in e for e in errs), errs)
        with self.assertRaises(AicoError):
            resolve_optional_skills(bad_key, strict=True)

        # Non-bool values (str / int / None) -> ERROR
        for bad_val in ("false", 0, 1, None):
            bad_type = dict(base_manifest, optional_skills={"aico-write-markdown": bad_val})
            errs, _ = validate_manifest(bad_type)
            self.assertTrue(any("真偽値" in e for e in errs), (bad_val, errs))
            with self.assertRaises(AicoError):
                resolve_optional_skills(bad_type, strict=True)

        # Non-dict optional_skills -> ERROR
        for bad_container in (["aico-write-markdown"], None, "aico-write-markdown"):
            bad_obj = dict(base_manifest, optional_skills=bad_container)
            errs, _ = validate_manifest(bad_obj)
            self.assertTrue(any("オブジェクト" in e for e in errs), (bad_container, errs))


if __name__ == "__main__":
    unittest.main()
