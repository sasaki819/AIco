"""Unit tests for template/management/scripts/_lib/ modules."""

from __future__ import annotations

import ast
import dataclasses
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import (
    INSTALLER_DIR,
    REPO_ROOT,
    SCRIPTS_LIB_ROOT,
    TEMPLATE_DIR,
    create_symlink_or_skip,
    git,
    init_git_repo,
    run_script,
    setup_installed_repo,
    snapshot_tree,
)

if str(SCRIPTS_LIB_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_LIB_ROOT))

from _lib import (  # noqa: E402
    agents_sync,
    cli,
    frontmatter,
    fs,
    git_utils,
    indexes,
    manifest,
    markdown_links,
    markers,
    naming,
    references,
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


class TestRewriteFrontmatter(unittest.TestCase):
    """rewrite_frontmatter() touches only the lines of changed keys (Spec 07 2.3)."""

    ORDER = ["id", "title", "status", "updated", "parent", "children", "discussions", "adrs"]
    # Keys are out of schema order on purpose, and the body has no newline at the end.
    TEXT = """\
---
# first comment
title: 'It''s: quoted'
id: "x-1"

status: open
children: [a, "b, c"]
# about discussions
discussions:
  - d1

  - "d: 2"

# last comment
updated: 2026-01-01 00:00:00
---

# Heading

---
status: open"""

    def _rewrite(self, new_data: dict, text: str = TEXT, key_order: list[str] | None = ORDER) -> str:
        result = frontmatter.rewrite_frontmatter(text, new_data, key_order)
        parsed, body = frontmatter.parse_frontmatter(result)
        self.assertEqual(parsed, new_data)
        self.assertEqual(body, frontmatter.parse_frontmatter(self.TEXT)[1])
        return result

    def test_only_changed_keys_are_rewritten(self) -> None:
        data, _ = frontmatter.parse_frontmatter(self.TEXT)
        assert data is not None
        # (key, new value, lines before, lines after)
        cases = (
            ("title", "a: b", "title: 'It''s: quoted'\n", 'title: "a: b"\n'),
            ("status", "done", "status: open\nchildren", "status: done\nchildren"),
            ("status", None, "status: open\nchildren", "status: null\nchildren"),
            ("children", ["a", "b, c", "d"], 'children: [a, "b, c"]\n', "children:\n  - a\n  - b, c\n  - d\n"),
            ("children", [], 'children: [a, "b, c"]\n', "children: []\n"),
            # a block list ends at its last element: blank lines inside it go, those after it stay
            ("discussions", ["d1"], '  - d1\n\n  - "d: 2"\n', "  - d1\n"),
            ("discussions", [], 'discussions:\n  - d1\n\n  - "d: 2"\n', "discussions: []\n"),
            ("updated", "2026-02-02 00:00:00", "2026-01-01 00:00:00", "2026-02-02 00:00:00"),
            # a missing key goes before the next one in the schema order, else at the end
            ("parent", "p-1", "children: [a", "parent: p-1\nchildren: [a"),
            ("adrs", ["r1"], "00:00:00\n---\n", "00:00:00\nadrs:\n  - r1\n---\n"),
            ("unknown", "x", "00:00:00\n---\n", "00:00:00\nunknown: x\n---\n"),
        )
        for key, value, before, after in cases:
            with self.subTest(key=key, value=value):
                self.assertEqual(self.TEXT.count(before), 1, before)
                expected = self.TEXT.replace(before, after)
                new_data = {**data, key: value}
                self.assertEqual(self._rewrite(new_data), expected)
                # CRLF records become LF, and nothing else changes
                self.assertEqual(self._rewrite(new_data, self.TEXT.replace("\n", "\r\n")), expected)

    def test_comments_beside_lists(self) -> None:
        """A comment, indented or not, neither ends a list nor makes the record unreadable."""
        text = """\
---
adrs: []
  # indented, below an empty list
children:
  # before the first
  - a
# between, not indented
  - b
  # after the last
updated: 2026-01-01 00:00:00
---

# Heading
"""
        data = {"adrs": [], "children": ["a", "b"], "updated": "2026-01-01 00:00:00"}
        self.assertEqual(frontmatter.parse_frontmatter(text)[0], data)
        children = text[text.index("children:") : text.index("  # after the last")]
        for key, value, before, after in (
            ("adrs", ["r1"], "adrs: []\n", "adrs:\n  - r1\n"),
            # comments inside a list go with its old lines, the one after it stays
            ("children", ["a", "b", "c"], children, "children:\n  - a\n  - b\n  - c\n"),
            ("children", [], children, "children: []\n"),
        ):
            with self.subTest(key=key, value=value):
                new_data = {**data, key: value}
                result = frontmatter.rewrite_frontmatter(text, new_data, self.ORDER)
                self.assertEqual(result, text.replace(before, after))
                self.assertEqual(frontmatter.parse_frontmatter(result)[0], new_data)

    def test_unchanged_added_and_removed_keys(self) -> None:
        data, _ = frontmatter.parse_frontmatter(self.TEXT)
        assert data is not None
        self.assertEqual(self._rewrite(data), self.TEXT)

        with self.subTest("a comment stays with the key below it"):
            added = self._rewrite({**data, "new": "n"}, key_order=["new", "discussions"])
            self.assertEqual(added, self.TEXT.replace("# about discussions\n", "new: n\n# about discussions\n"))

        with self.subTest("several keys at once"):
            new_data = {**data, "parent": "p-1", "adrs": [], "status": "done"}
            del new_data["title"]
            expected = (
                self.TEXT.replace("title: 'It''s: quoted'\n", "")
                .replace("status: open\nchildren", "status: done\nparent: p-1\nchildren")
                .replace("00:00:00\n---\n", "00:00:00\nadrs: []\n---\n")
            )
            self.assertEqual(self._rewrite(new_data), expected)

        for text in ("# no frontmatter\n", "\ufeff" + self.TEXT):
            with self.subTest(text=text[:5]), self.assertRaises(AicoError):
                frontmatter.rewrite_frontmatter(text, data)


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

    def test_hash_managed_markers_validation(self) -> None:
        blocks_none, errs_none = markers.validate_hash_managed_markers("* text=auto\n")
        self.assertEqual(blocks_none, [])
        self.assertEqual(errs_none, [])

        ok_text = "* text=auto\n\n# AICO:BEGIN\n/tools/aico text eol=lf\n# AICO:END\n# trailing\n"
        blocks_ok, errs_ok = markers.validate_hash_managed_markers(ok_text)
        self.assertEqual(errs_ok, [])
        self.assertEqual(len(blocks_ok), 1)
        self.assertEqual((blocks_ok[0].begin_line, blocks_ok[0].end_line), (2, 4))

        for bad in (
            "# AICO:BEGIN\n/tools/aico text eol=lf\n",
            "# AICO:END\n",
            "# AICO:BEGIN\n# AICO:BEGIN\n# AICO:END\n# AICO:END\n",
            "# AICO:BEGIN\na\n# AICO:END\n# AICO:BEGIN\nb\n# AICO:END\n",
        ):
            _, errs_bad = markers.validate_hash_managed_markers(bad)
            self.assertTrue(len(errs_bad) >= 1, f"Expected hash marker error for: {bad!r}")

    def test_split_lines_strict_and_eol_detection(self) -> None:
        self.assertEqual(markers.split_lines_strict(""), [])
        self.assertEqual(
            markers.split_lines_strict("a\r\nb\nc\rd"),
            [("a", "\r\n"), ("b", "\n"), ("c", "\r"), ("d", "")],
        )
        # Non-ASCII/vertical line separators (\x0b, \x0c, \u2028, \u2029) must NOT split lines
        special = "a\x0bb\x0cc\u2028d\u2029e\r\nf\r"
        self.assertEqual(
            markers.split_lines_strict(special),
            [("a\x0bb\x0cc\u2028d\u2029e", "\r\n"), ("f", "\r")],
        )
        self.assertEqual(markers.detect_insert_eol("a\r\nb\r\n"), "\r\n")
        self.assertEqual(markers.detect_insert_eol("a\r\nb"), "\r\n")
        self.assertEqual(markers.detect_insert_eol("a\r\nb\n"), "\n")
        self.assertEqual(markers.detect_insert_eol("a\rb\r"), "\n")
        self.assertEqual(markers.detect_insert_eol("no-eol"), "\n")
        self.assertEqual(markers.detect_insert_eol(""), "\n")
        self.assertTrue(markers.is_text_blank_strict("  \r\n\t\r\n  "))
        self.assertFalse(markers.is_text_blank_strict("  \rx"))

    def test_managed_block_preserve_eol_append_replace_remove_boundaries(self) -> None:
        inner = "@AGENTS.md"
        lf_block = "<!-- AICO:BEGIN -->\n@AGENTS.md\n<!-- AICO:END -->\n"
        crlf_block = "<!-- AICO:BEGIN -->\r\n@AGENTS.md\r\n<!-- AICO:END -->\r\n"

        # Append boundaries
        append_cases = [
            ("empty", "", lf_block),
            ("spaces_only", "   \r\n\t\r", lf_block),
            ("whitespace_only_line_kept", "# head\n   \n", "# head\n   \n\n" + lf_block),
            ("trailing_blank_one", "# head\n\n", "# head\n\n" + lf_block),
            ("trailing_blanks_two", "# head\n\n\n", "# head\n\n\n" + lf_block),
            ("crlf_body_with_eol", "# head\r\nline2\r\n", "# head\r\nline2\r\n\r\n" + crlf_block),
            ("crlf_trailing_blank", "# head\r\n\r\n", "# head\r\n\r\n" + crlf_block),
            ("no_trailing_eol_lf", "# head", "# head\n\n" + lf_block),
            ("no_trailing_eol_crlf", "# head\r\nbody", "# head\r\nbody\r\n\r\n" + crlf_block),
            ("lone_cr_only_eol", "# head\r", "# head\r\r" + lf_block),
            ("lone_cr_no_trailing_eol", "# head\rbody", "# head\rbody\n\n" + lf_block),
            ("mixed_eol_body", "# head\r\nbody\n", "# head\r\nbody\n\n" + lf_block),
        ]
        for label, src, expected in append_cases:
            with self.subTest("append", label=label):
                self.assertEqual(markers.append_managed_block_preserve_eol(src, inner), expected)

        for lone_cr_src in ("# head\r", "# head\rline2\r"):
            with self.subTest("lone_cr_roundtrip", src=lone_cr_src):
                appended = markers.append_managed_block_preserve_eol(lone_cr_src, inner)
                self.assertNotIn("\r\n", appended)
                self.assertEqual(markers.remove_managed_block_preserve_eol(appended), lone_cr_src)

        # Replace boundaries (outside untouched + end_eol unified to insert_eol or "" + insert_eol fallback)
        replace_cases = [
            (
                "crlf_middle",
                "# h\r\n\r\n<!-- AICO:BEGIN -->\nold\n<!-- AICO:END -->\r\n\r\n# tail\r\n",
                "# h\r\n\r\n<!-- AICO:BEGIN -->\r\n@AGENTS.md\r\n<!-- AICO:END -->\r\n\r\n# tail\r\n",
            ),
            (
                "eof_no_newline_preserved",
                "# h\r\n\r\n<!-- AICO:BEGIN -->\r\nold\r\n<!-- AICO:END -->",
                "# h\r\n\r\n<!-- AICO:BEGIN -->\r\n@AGENTS.md\r\n<!-- AICO:END -->",
            ),
            (
                "eof_lone_cr_normalized_to_insert_eol",
                "# h\n\n<!-- AICO:BEGIN -->\nold\n<!-- AICO:END -->\r",
                "# h\n\n<!-- AICO:BEGIN -->\n@AGENTS.md\n<!-- AICO:END -->\n",
            ),
            (
                "mixed_outside_uses_lf_inside",
                "# h\r\n\n<!-- AICO:BEGIN -->\r\nold\r\n<!-- AICO:END -->\r\n# t\r\n",
                "# h\r\n\n<!-- AICO:BEGIN -->\n@AGENTS.md\n<!-- AICO:END -->\n# t\r\n",
            ),
            (
                "marker_only_pure_crlf",
                "<!-- AICO:BEGIN -->\r\nold\r\n<!-- AICO:END -->\r\n",
                "<!-- AICO:BEGIN -->\r\n@AGENTS.md\r\n<!-- AICO:END -->\r\n",
            ),
            (
                "marker_only_pure_crlf_no_eof_eol",
                "<!-- AICO:BEGIN -->\r\nold\r\n<!-- AICO:END -->",
                "<!-- AICO:BEGIN -->\r\n@AGENTS.md\r\n<!-- AICO:END -->",
            ),
            (
                "outside_lf_inside_crlf_normalized",
                "# h\n\n<!-- AICO:BEGIN -->\r\nold\r\n<!-- AICO:END -->\r\n",
                "# h\n\n<!-- AICO:BEGIN -->\n@AGENTS.md\n<!-- AICO:END -->\n",
            ),
            (
                "outside_no_eol_tail_pure_crlf",
                "<!-- AICO:BEGIN -->\r\nold\r\n<!-- AICO:END -->\r\n# tail",
                "<!-- AICO:BEGIN -->\r\n@AGENTS.md\r\n<!-- AICO:END -->\r\n# tail",
            ),
        ]
        for label, src, expected in replace_cases:
            with self.subTest("replace", label=label):
                replaced = markers.replace_managed_block_preserve_eol(src, inner)
                self.assertEqual(replaced, expected)
                if label.startswith("marker_only_pure_crlf") or label == "outside_no_eol_tail_pure_crlf":
                    eols = {eol for _, eol in markers.split_lines_strict(replaced) if eol}
                    self.assertEqual(eols, {"\r\n"})

        # Remove boundaries
        remove_cases = [
            ("only_block", lf_block, None),
            ("only_blank_outside", "  \r\n\n<!-- AICO:BEGIN -->\r\n@AGENTS.md\r\n<!-- AICO:END -->\r\n\t\n", None),
            ("tail_single_blank_removed", "# h\r\n\r\n" + crlf_block, "# h\r\n"),
            ("tail_two_blanks_removes_only_one", "# h\n\n\n" + lf_block, "# h\n\n"),
            ("tail_whitespace_line_preserved", "# h\n   \n\n" + lf_block, "# h\n   \n"),
            ("tail_whitespace_line_only", "# h\n   \n" + lf_block, "# h\n   \n"),
            ("tail_lone_cr_preserved", "# h\r\r" + lf_block, "# h\r"),
            ("tail_no_eol_preserved", "# h\n" + lf_block, "# h\n"),
            ("head_single_blank_removed", crlf_block + "\r\n# tail\r\n", "# tail\r\n"),
            ("head_two_blanks_removes_only_one", lf_block + "\n\n# tail\n", "\n# tail\n"),
            ("middle_prefers_preceding_blank", "# h\n\n" + lf_block + "\n# tail\n", "# h\n\n# tail\n"),
            ("middle_fallback_to_following_blank", "# h\n" + lf_block + "\n# tail\n", "# h\n# tail\n"),
            ("middle_no_eol_tail_preserved", "# h\r\n\r\n" + crlf_block + "# tail", "# h\r\n# tail"),
        ]
        for label, src, expected in remove_cases:
            with self.subTest("remove", label=label):
                self.assertEqual(markers.remove_managed_block_preserve_eol(src), expected)

    def test_installer_standalone_helpers_match_markers_lib(self) -> None:
        def load_mod(mod_name: str, path: Path):
            spec = importlib.util.spec_from_file_location(mod_name, str(path))
            assert spec is not None and spec.loader is not None
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod

        inst_mod = load_mod("aico_test_install", INSTALLER_DIR / "install.py")
        upg_mod = load_mod("aico_test_upgrade", INSTALLER_DIR / "upgrade.py")

        samples = [
            "",
            "   \r\n\t\r",
            "a\r\nb\r\n",
            "a\nb\n",
            "a\rb\r",
            "a\r\nb\nc\rd",
            "a\x0bb\x0cc\u2028d\u2029e\r\n",
            "# head\n   \n",
            "# head\n\n",
            "# head\r\nbody",
            "# head\r",
        ]
        block_lines = ["<!-- AICO:BEGIN -->", "@AGENTS.md", "<!-- AICO:END -->"]
        inner = "@AGENTS.md"

        for text in samples:
            with self.subTest("split_detect_append", text=text):
                expected_split = markers.split_lines_strict(text)
                self.assertEqual(inst_mod._split_lines_strict(text), expected_split)
                self.assertEqual(upg_mod._split_lines_strict(text), expected_split)

                expected_eol = markers.detect_insert_eol(text)
                self.assertEqual(inst_mod._detect_insert_eol(inst_mod._split_lines_strict(text)), expected_eol)
                self.assertEqual(upg_mod._detect_insert_eol(upg_mod._split_lines_strict(text)), expected_eol)

                expected_app = markers.append_managed_block_preserve_eol(text, inner)
                self.assertEqual(inst_mod._append_managed_block(text, block_lines), expected_app)
                self.assertEqual(upg_mod._append_managed_block(text, block_lines), expected_app)

        replace_samples = [
            "<!-- AICO:BEGIN -->\nold\n<!-- AICO:END -->\n",
            "<!-- AICO:BEGIN -->\r\nold\r\n<!-- AICO:END -->\r\n",
            "<!-- AICO:BEGIN -->\r\nold\r\n<!-- AICO:END -->",
            "# h\r\n\r\n<!-- AICO:BEGIN -->\nold\n<!-- AICO:END -->\r\n\r\n# t\r\n",
            "# h\r\n<!-- AICO:BEGIN -->\r\nold\r\n<!-- AICO:END -->",
            "# h\n<!-- AICO:BEGIN -->\nold\n<!-- AICO:END -->\r",
            "# h\r\n\n<!-- AICO:BEGIN -->\r\nold\r\n<!-- AICO:END -->\n# t\n",
        ]
        for text in replace_samples:
            with self.subTest("replace", text=text):
                expected_rep = markers.replace_managed_block_preserve_eol(text, inner)
                self.assertEqual(upg_mod._replace_managed_block(text, block_lines), expected_rep)

        ga_block = ["# AICO:BEGIN", "/tools/aico text eol=lf", "/tools/aico.bat text eol=crlf", "# AICO:END"]
        for ga_src, ga_expected in (
            (
                "# AICO:BEGIN\r\nold\r\n# AICO:END\r\n",
                "# AICO:BEGIN\r\n/tools/aico text eol=lf\r\n/tools/aico.bat text eol=crlf\r\n# AICO:END\r\n",
            ),
            (
                "# AICO:BEGIN\r\nold\r\n# AICO:END",
                "# AICO:BEGIN\r\n/tools/aico text eol=lf\r\n/tools/aico.bat text eol=crlf\r\n# AICO:END",
            ),
        ):
            with self.subTest("hash_replace_pure_crlf", ga_src=ga_src):
                ga_out = upg_mod._upsert_hash_managed_block(ga_src, ga_block, "")
                self.assertEqual(ga_out, ga_expected)
                self.assertEqual({eol for _, eol in markers.split_lines_strict(ga_out) if eol}, {"\r\n"})

        html_marker_samples = [
            "plain\n",
            "<!-- AICO:BEGIN -->\nok\n<!-- AICO:END -->\r\n",
            "<!-- AICO:BEGIN -->\n<!-- AICO:END -->\n<!-- AICO:OVERRIDE:BEGIN -->\n<!-- AICO:OVERRIDE:END -->\n",
            "<!-- AICO:AUTO:BEGIN:list -->\n<!-- AICO:AUTO:END:list -->\n",
            "<!-- AICO:AUTO:BEGIN:Bad_Id -->\n<!-- AICO:AUTO:END:Bad_Id -->\n",
            "<!-- AICO:OVERRIDE:BEGIN -->\nfoo\n<!-- AICO:OVERRIDE:END -->\ntrailing text\n",
            "<!-- AICO:BEGIN -->\nunclosed\n",
            "<!-- AICO:END -->\n",
            "<!-- AICO:BEGIN -->\n<!-- AICO:BEGIN -->\n<!-- AICO:END -->\n<!-- AICO:END -->\n",
            "<!-- AICO:BEGIN -->\n<!-- AICO:OVERRIDE:BEGIN -->\n<!-- AICO:OVERRIDE:END -->\n<!-- AICO:END -->\n",
            "<!-- AICO:BEGIN -->\n<!-- AICO:OVERRIDE:END -->\n",
            "<!-- AICO:AUTO:BEGIN:a -->\n<!-- AICO:AUTO:END:b -->\n",
        ]
        for text in html_marker_samples:
            for check_override_trailing in (False, True):
                with self.subTest("html_markers", text=text, check_override_trailing=check_override_trailing):
                    m_blocks, m_errs = markers.validate_markers(
                        text, check_override_trailing=check_override_trailing
                    )
                    expected_blocks = [(b.kind, b.label, b.begin_line, b.end_line) for b in m_blocks]
                    i_blocks, i_errs = inst_mod._validate_html_markers(
                        text, check_override_trailing=check_override_trailing
                    )
                    u_blocks, u_errs = upg_mod._validate_html_markers(
                        text, check_override_trailing=check_override_trailing
                    )
                    self.assertEqual(i_blocks, expected_blocks)
                    self.assertEqual(u_blocks, expected_blocks)
                    self.assertEqual(i_errs, m_errs)
                    self.assertEqual(u_errs, m_errs)

        hash_marker_samples = [
            "* text=auto\r\n",
            "# AICO:BEGIN\r\n/tools/aico text eol=lf\r\n# AICO:END\r\n",
            "# AICO:BEGIN\nunclosed\n",
            "# AICO:END\n",
            "# AICO:BEGIN\n# AICO:BEGIN\n# AICO:END\n# AICO:END\n",
            "# AICO:BEGIN\na\n# AICO:END\n# AICO:BEGIN\nb\n# AICO:END\n",
        ]
        for text in hash_marker_samples:
            with self.subTest("hash_markers", text=text):
                h_blocks, h_errs = markers.validate_hash_managed_markers(text)
                expected_h = [(b.begin_line, b.end_line) for b in h_blocks]
                ih_blocks, ih_errs = inst_mod._validate_hash_managed_markers(text)
                uh_blocks, uh_errs = upg_mod._validate_hash_managed_markers(text)
                self.assertEqual(ih_blocks, expected_h)
                self.assertEqual(uh_blocks, expected_h)
                self.assertEqual(ih_errs, h_errs)
                self.assertEqual(uh_errs, h_errs)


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
            self.assertTrue(fs.read_text_utf8(bom_f).startswith("\ufeff"))
            with self.assertRaises(fs.UnreadableFileError) as cm:
                fs.read_text_utf8(bom_f, reject_bom=True)
            self.assertEqual((cm.exception.path, cm.exception.reason), (bom_f, fs.BOM_ISSUE))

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

    def test_preserve_eol_read_and_write_atomic(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            crlf_f = p / "crlf.md"
            crlf_bytes = b"a\r\nb\r\n"
            crlf_f.write_bytes(crlf_bytes)
            self.assertEqual(fs.read_text_utf8(crlf_f, preserve_eol=True), "a\r\nb\r\n")
            self.assertEqual(fs.read_text_utf8(crlf_f, preserve_eol=False), "a\nb\n")

            mixed_f = p / "mixed.md"
            mixed_f.write_bytes(b"a\r\nb\nc\rd")
            self.assertEqual(fs.read_text_utf8(mixed_f, preserve_eol=True), "a\r\nb\nc\rd")

            bom_f = p / "bom.md"
            bom_f.write_bytes(b"\xef\xbb\xbfa\r\n")
            self.assertEqual(fs.read_text_utf8(bom_f, reject_bom=False, preserve_eol=True), "\ufeffa\r\n")
            with self.assertRaises(fs.UnreadableFileError) as cm:
                fs.read_text_utf8(bom_f, reject_bom=True, preserve_eol=True)
            self.assertEqual(cm.exception.reason, fs.BOM_ISSUE)

            # write_text_atomic(preserve_eol=True): preserves CRLF, mixed, lone CR; raw byte compare skips identical
            target = p / "preserved.md"
            raw_mixed = "a\r\nb\nc\rd"
            self.assertTrue(fs.write_text_atomic(target, raw_mixed, preserve_eol=True))
            self.assertEqual(target.read_bytes(), b"a\r\nb\nc\rd")
            mtime1 = target.stat().st_mtime_ns
            self.assertFalse(fs.write_text_atomic(target, raw_mixed, preserve_eol=True))
            self.assertFalse(fs.write_text_atomic(target, raw_mixed, dry_run=True, preserve_eol=True))
            self.assertEqual(target.stat().st_mtime_ns, mtime1)

            # Changing only EOL is detected as diff under preserve_eol=True
            self.assertTrue(fs.write_text_atomic(target, "a\nb\nc\nd", dry_run=True, preserve_eol=True))
            self.assertTrue(fs.write_text_atomic(target, "a\nb\nc\nd", preserve_eol=True))
            self.assertEqual(target.read_bytes(), b"a\nb\nc\nd")

            # Existing BOM triggers rewrite under preserve_eol=True when target omits BOM
            bom_target = p / "bom_target.md"
            bom_target.write_bytes(b"\xef\xbb\xbfa\r\n")
            self.assertTrue(fs.write_text_atomic(bom_target, "a\r\n", preserve_eol=True))
            self.assertEqual(bom_target.read_bytes(), b"a\r\n")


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

    def test_plan_link_rewrites_ignores_arbitrary_areas_and_symlinks_but_rejects_unreadable_managed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            mgmt = base / "repo" / "management"
            disc = mgmt / "02.discussions" / "d1.md"
            tkt_dir = mgmt / "04.tickets" / "t1"
            tkt_idx = tkt_dir / "index.md"
            tkt_art = tkt_dir / "artifacts" / "evidence.md"
            tkt_art_bad = tkt_dir / "artifacts" / "non_utf8.md"
            custom_ref = mgmt / "custom" / "note.md"
            custom_bad = mgmt / "custom" / "bad.md"
            rb_att = mgmt / "05.runbooks" / "rb1" / "records" / "r1" / "attachment.md"
            for p in (disc, tkt_idx, tkt_art, tkt_art_bad, custom_ref, custom_bad, rb_att):
                p.parent.mkdir(parents=True, exist_ok=True)

            disc.write_text("# D1\n\nSee [tkt](../04.tickets/t1/index.md)\n", encoding="utf-8", newline="\n")
            tkt_idx.write_text("# T1\n\nSee [disc](../../02.discussions/d1.md)\n", encoding="utf-8", newline="\n")
            tkt_art.write_text("# Ev\n\nSee [disc](../../../02.discussions/d1.md)\n", encoding="utf-8", newline="\n")
            tkt_art_bad.write_bytes(b"\x82\xa0non-utf8\n")
            custom_ref.write_text("# Custom\n\nSee [tkt](../04.tickets/t1/index.md)\n", encoding="utf-8", newline="\n")
            custom_bad.write_bytes(b"\xff\xfeinvalid\n")
            rb_att.write_bytes(b"\x82\xa0rb-non-utf8\n")

            new_tkt_dir = mgmt / "04.tickets" / "archived" / "t1"
            plans = markdown_links.plan_link_rewrites_for_move(mgmt, tkt_dir, new_tkt_dir)
            rewritten_paths = {p.file_path for p in plans}
            self.assertEqual(rewritten_paths, {disc, new_tkt_dir / "index.md"})
            self.assertEqual(tkt_art.read_text(encoding="utf-8"), "# Ev\n\nSee [disc](../../../02.discussions/d1.md)\n")
            self.assertEqual(custom_ref.read_text(encoding="utf-8"), "# Custom\n\nSee [tkt](../04.tickets/t1/index.md)\n")

            # Managed record with non-UTF-8 must still fail closed
            disc_bad = mgmt / "02.discussions" / "d_bad.md"
            disc_bad.write_bytes(b"\x82\xa0bad\n")
            with self.assertRaises(fs.UnreadableFileError):
                markdown_links.plan_link_rewrites_for_move(mgmt, tkt_dir, new_tkt_dir)
            disc_bad.unlink()

            # Symlink at managed path or in arbitrary area pointing to managed file is ignored (no duplicate plan)
            art_link = tkt_dir / "artifacts" / "link_to_disc.md"
            managed_link = mgmt / "02.discussions" / "d_link.md"
            create_symlink_or_skip(self, art_link, disc)
            create_symlink_or_skip(self, managed_link, disc)
            plans_with_links = markdown_links.plan_link_rewrites_for_move(mgmt, tkt_dir, new_tkt_dir)
            self.assertEqual({p.file_path for p in plans_with_links}, {disc, new_tkt_dir / "index.md"})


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

    def test_classify_and_is_managed_markdown_logical_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            mgmt = base / "repo" / "management"
            mgmt.mkdir(parents=True)

            managed_cases = [
                ("index.md", "index", True, True),
                ("01.manual/01.getting-started.md", "manual", True, True),
                ("01.manual/sub/guide.md", "manual", True, True),
                ("templates/tickets/index.md", "template", False, True),
                ("templates/optional-skills/aico-archive.md", "template", False, True),
                ("02.discussions/index.md", "index", True, True),
                ("02.discussions/d1.md", "discussion", True, True),
                ("02.discussions/archived/d1.md", "discussion", True, True),
                ("03.adr/index.md", "index", True, True),
                ("03.adr/a1.md", "adr", True, True),
                ("03.adr/archived/a1.md", "adr", True, True),
                ("04.tickets/index.md", "index", True, True),
                ("04.tickets/t1/index.md", "ticket", True, True),
                ("04.tickets/t1/plan.md", "ticket_plan", True, True),
                ("04.tickets/t1/notes/001.md", "ticket_note", True, True),
                ("04.tickets/t1/review/index.md", "review_index", True, True),
                ("04.tickets/t1/review/findings/001.md", "review_finding_ticket", True, True),
                ("04.tickets/archived/t1/index.md", "ticket", True, True),
                ("04.tickets/archived/t1/plan.md", "ticket_plan", True, True),
                ("04.tickets/archived/t1/notes/001.md", "ticket_note", True, True),
                ("04.tickets/archived/t1/review/index.md", "review_index", True, True),
                ("04.tickets/archived/t1/review/findings/001.md", "review_finding_ticket", True, True),
                ("05.runbooks/index.md", "index", True, True),
                ("05.runbooks/rb1/runbook.md", "runbook", True, True),
                ("05.runbooks/rb1/records/r1/index.md", "runbook_record", True, True),
                ("05.runbooks/rb1/records/r1/review/index.md", "review_index", True, True),
                ("05.runbooks/rb1/records/r1/review/findings/001.md", "review_finding_runbook", True, True),
                ("05.runbooks/archived/rb1/runbook.md", "runbook", True, True),
                ("05.runbooks/archived/rb1/records/archived/r1/index.md", "runbook_record", True, True),
                ("05.runbooks/archived/rb1/records/archived/r1/review/index.md", "review_index", True, True),
                (
                    "05.runbooks/archived/rb1/records/archived/r1/review/findings/001.md",
                    "review_finding_runbook",
                    True,
                    True,
                ),
            ]
            for rel, expected_kind, inc_false, inc_true in managed_cases:
                p = mgmt / rel
                self.assertEqual(validation.classify_managed_markdown(p, mgmt), expected_kind, rel)
                self.assertEqual(validation.is_managed_markdown(p, mgmt, include_templates=False), inc_false, rel)
                self.assertEqual(validation.is_managed_markdown(p, mgmt, include_templates=True), inc_true, rel)

            unmanaged_rels = [
                "custom/note.md",
                "custom/skills/aico-review.md",
                "custom/04.tickets/t1/index.md",
                "04.tickets/t1/artifacts/report.md",
                "04.tickets/archived/t1/artifacts/sub/report.md",
                "04.tickets/t1/extra.md",
                "04.tickets/t1/review/extra.md",
                "05.runbooks/rb1/notes.md",
                "05.runbooks/rb1/records/r1/evidence.md",
                "05.runbooks/rb1/records/r1/attachments/log.md",
                "02.discussions/sub/d1.md",
                "03.adr/sub/a1.md",
                "extra/doc.md",
                "01.manual/readme.txt",
            ]
            for rel in unmanaged_rels:
                p = mgmt / rel
                self.assertEqual(validation.classify_managed_markdown(p, mgmt), "other", rel)
                self.assertFalse(validation.is_managed_markdown(p, mgmt, include_templates=False), rel)
                self.assertFalse(validation.is_managed_markdown(p, mgmt, include_templates=True), rel)

            # Outside management_root -> "other"
            outside = base / "outside.md"
            self.assertEqual(validation.classify_managed_markdown(outside, mgmt), "other")

            # Symlink inside arbitrary area pointing to managed record must remain "other" (no resolve())
            managed_target = mgmt / "02.discussions" / "d1.md"
            managed_target.parent.mkdir(parents=True)
            managed_target.write_text("# D1\n", encoding="utf-8", newline="\n")
            art_dir = mgmt / "04.tickets" / "t1" / "artifacts"
            art_dir.mkdir(parents=True)
            art_link = art_dir / "link.md"
            create_symlink_or_skip(self, art_link, managed_target)
            self.assertEqual(validation.classify_managed_markdown(art_link, mgmt), "other")
            self.assertFalse(validation.is_managed_markdown(art_link, mgmt, include_templates=True))

            # Symlink at managed logical path pointing outside must keep its managed kind
            managed_link = mgmt / "02.discussions" / "ext.md"
            outside.write_text("# Out\n", encoding="utf-8", newline="\n")
            create_symlink_or_skip(self, managed_link, outside)
            self.assertEqual(validation.classify_managed_markdown(managed_link, mgmt), "discussion")
            self.assertTrue(validation.is_managed_markdown(managed_link, mgmt, include_templates=False))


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

    def test_optional_skill_originals_mixed_conflict_and_missing_skill_md(self) -> None:
        from _lib.manifest import OPTIONAL_SKILLS

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            opt_dir = repo / "management" / "templates" / "optional-skills"
            opt_dir.mkdir(parents=True)

            # Mix single .md and directory-type originals, plus __pycache__ / .pyc noise (ignored)
            for name in ("aico-ticket-pr", "aico-create-runbook", "aico-runbook-run", "aico-archive", "aico-feedback"):
                (opt_dir / f"{name}.md").write_text(
                    f"---\nname: {name}\ndescription: {name}\n---\n",
                    encoding="utf-8",
                    newline="\n",
                )
            (opt_dir / "__pycache__").mkdir()
            (opt_dir / "__pycache__" / "junk.pyc").write_bytes(b"\x00\x01")
            (opt_dir / "stale.pyc").write_bytes(b"\x00\x01")

            wm_dir = opt_dir / "aico-write-markdown"
            (wm_dir / "references" / "nested").mkdir(parents=True)
            (wm_dir / "__pycache__").mkdir()
            (wm_dir / "__pycache__" / "ignored.pyc").write_bytes(b"\x00")
            (wm_dir / "ignored.pyo").write_bytes(b"\x00")
            (wm_dir / "SKILL.md").write_text(
                "---\nname: aico-write-markdown\ndescription: wm\n---\n",
                encoding="utf-8",
                newline="\n",
            )
            (wm_dir / "references" / "writing-guide.md").write_text("# Guide\n", encoding="utf-8", newline="\n")
            (wm_dir / "references" / "nested" / "note.md").write_text("# Note\n", encoding="utf-8", newline="\n")

            resolved, errs = agents_sync.resolve_all_optional_skills_originals(
                opt_dir, repo, OPTIONAL_SKILLS, check_encoding=True
            )
            self.assertEqual(errs, [], errs)
            self.assertEqual(set(resolved.keys()), set(OPTIONAL_SKILLS))
            self.assertEqual(list(resolved["aico-feedback"].keys()), ["SKILL.md"])
            self.assertEqual(
                sorted(resolved["aico-write-markdown"].keys()),
                ["SKILL.md", "references/nested/note.md", "references/writing-guide.md"],
            )

            # Conflict: both <name>.md and <name>/ exist -> fail-closed error
            (opt_dir / "aico-write-markdown.md").write_text(
                "---\nname: aico-write-markdown\ndescription: dup\n---\n",
                encoding="utf-8",
                newline="\n",
            )
            fmap_conflict, conflict_errs = agents_sync.resolve_optional_skill_original(
                opt_dir, "aico-write-markdown", repo, check_encoding=True
            )
            self.assertEqual(fmap_conflict, {})
            self.assertTrue(any("競合" in e for e in conflict_errs), conflict_errs)

            resolved_part, all_errs = agents_sync.resolve_all_optional_skills_originals(
                opt_dir, repo, OPTIONAL_SKILLS, check_encoding=True
            )
            self.assertNotIn("aico-write-markdown", resolved_part)
            self.assertIn("aico-feedback", resolved_part)
            self.assertTrue(any("競合" in e for e in all_errs), all_errs)
            (opt_dir / "aico-write-markdown.md").unlink()

            # Missing SKILL.md inside directory-type original -> ERROR
            (wm_dir / "SKILL.md").unlink()
            fmap_miss, miss_errs = agents_sync.resolve_optional_skill_original(
                opt_dir, "aico-write-markdown", repo, check_encoding=True
            )
            self.assertEqual(fmap_miss, {})
            self.assertTrue(any("SKILL.md が存在しません" in e for e in miss_errs), miss_errs)

            # SKILL.md is a directory instead of a file -> ERROR
            (wm_dir / "SKILL.md").mkdir()
            fmap_dir_md, dir_md_errs = agents_sync.resolve_optional_skill_original(
                opt_dir, "aico-write-markdown", repo, check_encoding=True
            )
            self.assertEqual(fmap_dir_md, {})
            self.assertTrue(any("ディレクトリではなくファイル" in e for e in dir_md_errs), dir_md_errs)

            # Neither .md nor dir exists -> ERROR
            fmap_none, none_errs = agents_sync.resolve_optional_skill_original(
                opt_dir, "aico-nonexistent", repo, check_encoding=True
            )
            self.assertEqual(fmap_none, {})
            self.assertTrue(any("退避原本が存在しません" in e for e in none_errs), none_errs)

    def test_diagnose_sync_collects_all_original_errors_without_aborting(self) -> None:
        from _lib.manifest import AicoContext

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "repo"
            mgmt = repo / "management"
            opt_dir = mgmt / "templates" / "optional-skills"
            opt_dir.mkdir(parents=True)

            # 1. Valid directory skill + valid single .md skill (must still be planned in writes)
            wm_dir = opt_dir / "aico-write-markdown"
            (wm_dir / "references").mkdir(parents=True)
            (wm_dir / "SKILL.md").write_text("---\nname: aico-write-markdown\ndescription: ok\n---\n", encoding="utf-8", newline="\n")
            (wm_dir / "references" / "writing-guide.md").write_text("# Guide\n", encoding="utf-8", newline="\n")
            (opt_dir / "aico-runbook-run.md").write_text("---\nname: aico-runbook-run\ndescription: ok\n---\n", encoding="utf-8", newline="\n")

            # 2. Conflict (.md and dir both exist)
            (opt_dir / "aico-ticket-pr.md").write_text("---\nname: aico-ticket-pr\ndescription: c1\n---\n", encoding="utf-8", newline="\n")
            (opt_dir / "aico-ticket-pr").mkdir()
            (opt_dir / "aico-ticket-pr" / "SKILL.md").write_text("---\nname: aico-ticket-pr\ndescription: c2\n---\n", encoding="utf-8", newline="\n")

            # 3. Missing SKILL.md
            (opt_dir / "aico-create-runbook" / "references").mkdir(parents=True)
            (opt_dir / "aico-create-runbook" / "references" / "extra.md").write_text("# Extra\n", encoding="utf-8", newline="\n")

            # 4. Non-UTF-8 single .md
            (opt_dir / "aico-archive.md").write_bytes(b"\xff\xfeinvalid-utf8")

            # 5. Directory skill with CRLF, BOM, non-UTF-8, scripts/, forbidden extensions, and symlinks
            fb_dir = opt_dir / "aico-feedback"
            (fb_dir / "references").mkdir(parents=True)
            (fb_dir / "scripts").mkdir(parents=True)
            (fb_dir / "scripts" / "helper.txt").write_text("bad\n", encoding="utf-8", newline="\n")
            (fb_dir / "SKILL.md").write_bytes(b"---\r\nname: aico-feedback\r\ndescription: crlf\r\n---\r\n")
            (fb_dir / "references" / "bom.md").write_bytes(b"\xef\xbb\xbf# BOM\n")
            (fb_dir / "references" / "bad_utf8.md").write_bytes(b"\xff\xfe\x00bad")
            (fb_dir / "references" / "bad.py").write_text("print(1)\n", encoding="utf-8", newline="\n")
            (fb_dir / "references" / "bad.sh").write_text("echo 1\n", encoding="utf-8", newline="\n")

            # 6. Direct stray scripts/ and forbidden ext at optional-skills/ root
            (opt_dir / "scripts").mkdir()
            (opt_dir / "stray.ps1").write_text("Write-Host 1\n", encoding="utf-8", newline="\n")

            outside_file = base / "outside.md"
            outside_file.write_text("# Outside\n", encoding="utf-8", newline="\n")
            symlink_supported = True
            try:
                (fb_dir / "references" / "outside_link.md").symlink_to(outside_file)
                (fb_dir / "references" / "broken_link.md").symlink_to(fb_dir / "references" / "missing_target.md")
            except OSError as exc:
                if os.name == "nt" and getattr(exc, "winerror", None) == 1314:
                    symlink_supported = False
                else:
                    raise

            ctx = AicoContext(
                repo_root=repo,
                management_root=mgmt,
                manifest_path=mgmt / "aico-manifest.json",
                manifest={
                    "tools": ["claude"],
                    "optional_skills": {
                        "aico-write-markdown": True,
                        "aico-ticket-pr": True,
                        "aico-create-runbook": True,
                        "aico-runbook-run": True,
                        "aico-archive": True,
                        "aico-feedback": True,
                    },
                },
            )

            # plan_sync(..., collect_errors=True) and diagnose_sync must collect ALL errors without aborting
            plan = agents_sync.plan_sync(ctx, only="skills", collect_errors=True)
            drifts, diag_errs, _ = agents_sync.diagnose_sync(ctx, only="skills")
            self.assertEqual(plan.errors, diag_errs)

            joined = "\n".join(plan.errors)
            self.assertIn("aico-ticket-pr", joined)
            self.assertIn("競合", joined)
            self.assertIn("aico-create-runbook", joined)
            self.assertIn("SKILL.md が存在しません", joined)
            self.assertIn("aico-archive.md", joined)
            self.assertIn("aico-feedback/SKILL.md", joined)
            self.assertIn("CRLF", joined)
            self.assertIn("aico-feedback/references/bom.md", joined)
            self.assertIn("BOM", joined)
            self.assertIn("aico-feedback/references/bad_utf8.md", joined)
            self.assertIn("aico-feedback/references/bad.py", joined)
            self.assertIn("aico-feedback/references/bad.sh", joined)
            self.assertIn("aico-feedback/scripts", joined)
            self.assertIn("optional-skills/scripts", joined)
            self.assertIn("stray.ps1", joined)
            if symlink_supported:
                self.assertIn("outside_link.md", joined)
                self.assertIn("broken_link.md", joined)

            # Valid optional skills were still planned despite errors on other skills
            planned_write_rels = {p.relative_to(repo).as_posix() for p, _ in plan.writes}
            self.assertIn(".agents/skills/aico-write-markdown/SKILL.md", planned_write_rels)
            self.assertIn(".agents/skills/aico-write-markdown/references/writing-guide.md", planned_write_rels)
            self.assertIn(".agents/skills/aico-runbook-run/SKILL.md", planned_write_rels)
            self.assertTrue(drifts)

            # collect_errors=False remains fail-closed
            with self.assertRaises(AicoError):
                agents_sync.plan_sync(ctx, only="skills", collect_errors=False)

    def test_optional_skill_symlink_guards_with_skip(self) -> None:
        from _lib.manifest import AicoContext

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "repo"
            mgmt = repo / "management"
            opt_dir = mgmt / "templates" / "optional-skills"
            opt_dir.mkdir(parents=True)

            outside_dir = base / "outside_dir"
            outside_dir.mkdir()
            (outside_dir / "SKILL.md").write_text("---\nname: ext\ndescription: ext\n---\n", encoding="utf-8", newline="\n")
            outside_file = outside_dir / "secret.md"
            outside_file.write_text("# Secret\n", encoding="utf-8", newline="\n")

            create_symlink_or_skip(self, opt_dir / "aico-archive.md", outside_file)
            create_symlink_or_skip(self, opt_dir / "aico-ticket-pr", outside_dir)
            (opt_dir / "aico-feedback").mkdir()
            (opt_dir / "aico-feedback" / "SKILL.md").write_text(
                "---\nname: aico-feedback\ndescription: ok\n---\n",
                encoding="utf-8",
                newline="\n",
            )
            create_symlink_or_skip(self, opt_dir / "aico-feedback" / "broken.md", opt_dir / "aico-feedback" / "missing.md")

            for name in ("aico-write-markdown", "aico-create-runbook", "aico-runbook-run"):
                (opt_dir / f"{name}.md").write_text(
                    f"---\nname: {name}\ndescription: ok\n---\n",
                    encoding="utf-8",
                    newline="\n",
                )

            ctx = AicoContext(
                repo_root=repo,
                management_root=mgmt,
                manifest_path=mgmt / "aico-manifest.json",
                manifest={"tools": ["claude"]},
            )
            _, errs, _ = agents_sync.diagnose_sync(ctx, only="skills")
            joined = "\n".join(errs)
            self.assertIn("aico-archive.md", joined)
            self.assertIn("aico-ticket-pr", joined)
            self.assertIn("aico-feedback/broken.md", joined)
            self.assertIn("リポジトリ外", joined)
            self.assertIn("破損シンボリックリンク", joined)

    def test_iter_skill_files_limited_to_aico_real_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_skills = base / "repo" / ".agents" / "skills"
            (src_skills / "aico-core" / "references").mkdir(parents=True)
            (src_skills / "aico-core" / "__pycache__").mkdir(parents=True)
            (src_skills / "aico-core" / "SKILL.md").write_text("# core\n", encoding="utf-8", newline="\n")
            (src_skills / "aico-core" / "references" / "ref.md").write_text("# ref\n", encoding="utf-8", newline="\n")
            (src_skills / "aico-core" / "__pycache__" / "x.pyc").write_bytes(b"pyc")
            (src_skills / "aico-core" / "x.pyc").write_bytes(b"pyc")

            # Non-aico custom skills (binary PNG, Shift_JIS, scripts/, complex YAML, broken SKILL.md) & stray SKILL.md
            own = src_skills / "my-custom"
            (own / "scripts").mkdir(parents=True)
            (own / "SKILL.md").write_bytes(b"\x82\xa0broken\n")
            (own / "icon.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
            (own / "sjis.txt").write_bytes("日本語\n".encode("cp932"))
            (own / "scripts" / "run.sh").write_text("echo 1\n", encoding="utf-8", newline="\n")
            (src_skills / "SKILL.md").write_text("# stray\n", encoding="utf-8", newline="\n")

            ext_dir = base / "ext_aico"
            ext_dir.mkdir()
            (ext_dir / "SKILL.md").write_text("# ext\n", encoding="utf-8", newline="\n")
            create_symlink_or_skip(self, src_skills / "aico-linked", ext_dir)
            create_symlink_or_skip(self, src_skills / "aico-core" / "link.md", ext_dir / "SKILL.md")

            rels = [p.relative_to(src_skills).as_posix() for p in agents_sync.iter_skill_files(src_skills)]
            self.assertEqual(rels, ["aico-core/SKILL.md", "aico-core/references/ref.md"])

    def test_sync_skill_non_interference_unreadable_and_target_root_guards(self) -> None:
        from _lib.manifest import AicoContext

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "repo"
            mgmt = repo / "management"
            opt_dir = mgmt / "templates" / "optional-skills"
            opt_dir.mkdir(parents=True)
            for name in agents_sync.OPTIONAL_SKILLS:
                (opt_dir / f"{name}.md").write_text(
                    f"---\nname: {name}\ndescription: {name}\n---\n\n# {name}\n",
                    encoding="utf-8",
                    newline="\n",
                )

            src_skills = repo / ".agents" / "skills"
            # Core skill + unreadable disabled optional leftover + unreadable orphan inside enabled optional
            (src_skills / "aico-review").mkdir(parents=True)
            (src_skills / "aico-review" / "SKILL.md").write_text(
                "---\nname: aico-review\ndescription: review\n---\n\n# aico-review\n",
                encoding="utf-8",
                newline="\n",
            )
            (src_skills / "aico-archive").mkdir(parents=True)
            (src_skills / "aico-archive" / "SKILL.md").write_bytes(b"\xff\xfeunreadable-disabled")
            (src_skills / "aico-feedback").mkdir(parents=True)
            (src_skills / "aico-feedback" / "SKILL.md").write_text(
                "---\nname: aico-feedback\ndescription: fb\n---\n\n# aico-feedback\n",
                encoding="utf-8",
                newline="\n",
            )
            (src_skills / "aico-feedback" / "orphan_bad.md").write_bytes(b"\x82\xa0orphan")

            # Non-aico custom skills in source AND target
            (src_skills / "my-custom" / "scripts").mkdir(parents=True)
            (src_skills / "my-custom" / "SKILL.md").write_bytes(b"\x82\xa0bad\n")
            (src_skills / "my-custom" / "icon.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            (src_skills / "my-custom" / "scripts" / "tool.py").write_text("print(1)\n", encoding="utf-8", newline="\n")
            (repo / ".claude" / "skills" / "dst-custom").mkdir(parents=True)
            (repo / ".claude" / "skills" / "dst-custom" / "SKILL.md").write_text("keep\n", encoding="utf-8", newline="\n")
            (repo / ".claude" / "skills" / "aico-orphan").mkdir(parents=True)
            (repo / ".claude" / "skills" / "aico-orphan" / "SKILL.md").write_text("old\n", encoding="utf-8", newline="\n")
            (repo / ".claude" / "skills" / "aico-file").write_text("old\n", encoding="utf-8", newline="\n")
            create_symlink_or_skip(self, repo / ".claude" / "skills" / "aico-broken", repo / "missing")

            opt_cfg = {name: (name != "aico-archive") for name in agents_sync.OPTIONAL_SKILLS}
            ctx = AicoContext(
                repo_root=repo,
                management_root=mgmt,
                manifest_path=mgmt / "aico-manifest.json",
                manifest={"tools": ["claude", "copilot"], "optional_skills": opt_cfg},
            )

            plan = agents_sync.plan_sync(ctx, only="skills", collect_errors=True)
            self.assertEqual(plan.errors, [], plan.errors)
            self.assertEqual(plan.skill_md_errors, [], plan.skill_md_errors)
            agents_sync.apply_sync(ctx, only="skills", plan=plan)

            self.assertFalse((src_skills / "aico-archive").exists())
            self.assertFalse((src_skills / "aico-feedback" / "orphan_bad.md").exists())
            self.assertFalse((repo / ".claude" / "skills" / "aico-orphan").exists())
            self.assertFalse((repo / ".claude" / "skills" / "aico-file").exists())
            self.assertFalse((repo / ".claude" / "skills" / "aico-broken").is_symlink())
            self.assertFalse((repo / ".claude" / "skills" / "my-custom").exists())
            self.assertFalse((repo / ".github" / "skills" / "my-custom").exists())
            self.assertTrue((repo / ".claude" / "skills" / "dst-custom" / "SKILL.md").is_file())
            self.assertTrue((repo / ".claude" / "skills" / "aico-review" / "SKILL.md").is_file())

            # Target root as regular file -> fail-closed when enabled, preserved when disabled
            gh_skills = repo / ".github" / "skills"
            shutil.rmtree(gh_skills)
            gh_skills.write_text("user-file\n", encoding="utf-8", newline="\n")
            plan_file = agents_sync.plan_sync(ctx, only="skills", collect_errors=True)
            self.assertTrue(any(".github/skills" in e for e in plan_file.errors), plan_file.errors)
            with self.assertRaises(AicoError):
                agents_sync.plan_sync(ctx, only="skills", collect_errors=False)
            self.assertEqual(gh_skills.read_text(encoding="utf-8"), "user-file\n")

            ctx_no_gh = dataclasses.replace(ctx, manifest={"tools": ["claude"], "optional_skills": opt_cfg})
            plan_no_gh = agents_sync.plan_sync(ctx_no_gh, only="skills", collect_errors=False)
            self.assertEqual(plan_no_gh.errors, [])
            agents_sync.apply_sync(ctx_no_gh, only="skills", plan=plan_no_gh)
            self.assertEqual(gh_skills.read_text(encoding="utf-8"), "user-file\n")

            # Target root as symlink -> fail-closed when enabled, preserved when disabled
            ext_skills = base / "ext_skills"
            ext_skills.mkdir()
            (ext_skills / "keep.txt").write_text("keep\n", encoding="utf-8", newline="\n")
            gh_skills.unlink()
            create_symlink_or_skip(self, gh_skills, ext_skills)
            plan_sym = agents_sync.plan_sync(ctx, only="skills", collect_errors=True)
            self.assertTrue(any(".github/skills" in e for e in plan_sym.errors), plan_sym.errors)
            with self.assertRaises(AicoError):
                agents_sync.plan_sync(ctx, only="skills", collect_errors=False)
            self.assertTrue(gh_skills.is_symlink())
            self.assertTrue((ext_skills / "keep.txt").is_file())

            agents_sync.apply_sync(ctx_no_gh, only="skills")
            self.assertTrue(gh_skills.is_symlink())
            self.assertTrue((ext_skills / "keep.txt").is_file())

    def test_sync_skill_tool_disable_cleans_only_aico_and_preserves_custom_and_empty_roots(self) -> None:
        from _lib.manifest import AicoContext

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "repo"
            mgmt = repo / "management"
            opt_dir = mgmt / "templates" / "optional-skills"
            opt_dir.mkdir(parents=True)
            for name in agents_sync.OPTIONAL_SKILLS:
                (opt_dir / f"{name}.md").write_text(
                    f"---\nname: {name}\ndescription: {name}\n---\n\n# {name}\n",
                    encoding="utf-8",
                    newline="\n",
                )
            (repo / ".agents" / "skills" / "aico-review").mkdir(parents=True)
            (repo / ".agents" / "skills" / "aico-review" / "SKILL.md").write_text(
                "---\nname: aico-review\ndescription: review\n---\n\n# aico-review\n",
                encoding="utf-8",
                newline="\n",
            )

            # Case 1: claude has custom skill + aico-* -> only aico-* removed, .claude/skills/ kept
            (repo / ".claude" / "skills" / "my-own").mkdir(parents=True)
            (repo / ".claude" / "skills" / "my-own" / "SKILL.md").write_text("# own\n", encoding="utf-8", newline="\n")
            (repo / ".claude" / "skills" / "aico-review").mkdir(parents=True)
            (repo / ".claude" / "skills" / "aico-review" / "SKILL.md").write_text("old\n", encoding="utf-8", newline="\n")

            # Case 2: copilot has only empty .github/skills (no aico-*) -> empty dir untouched
            (repo / ".github" / "skills").mkdir(parents=True)

            ctx = AicoContext(
                repo_root=repo,
                management_root=mgmt,
                manifest_path=mgmt / "aico-manifest.json",
                manifest={"tools": ["codex"], "optional_skills": {n: False for n in agents_sync.OPTIONAL_SKILLS}},
            )
            agents_sync.apply_sync(ctx, only="skills")
            self.assertFalse((repo / ".claude" / "skills" / "aico-review").exists())
            self.assertTrue((repo / ".claude" / "skills" / "my-own" / "SKILL.md").is_file())
            self.assertTrue((repo / ".github" / "skills").is_dir())

            # Case 3: claude has ONLY aico-* -> removing aico-* empties .claude/skills and cleans it up
            shutil.rmtree(repo / ".claude" / "skills" / "my-own")
            (repo / ".claude" / "skills" / "aico-review").mkdir(parents=True)
            (repo / ".claude" / "skills" / "aico-review" / "SKILL.md").write_text("old\n", encoding="utf-8", newline="\n")
            agents_sync.apply_sync(ctx, only="skills")
            self.assertFalse((repo / ".claude" / "skills").exists())

    def test_core_skill_md_symlink_guard_and_nested_skill_md_error_routing(self) -> None:
        from _lib.manifest import AicoContext

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "repo"
            mgmt = repo / "management"
            opt_dir = mgmt / "templates" / "optional-skills"
            opt_dir.mkdir(parents=True)
            for name in agents_sync.OPTIONAL_SKILLS:
                (opt_dir / f"{name}.md").write_text(
                    f"---\nname: {name}\ndescription: {name}\n---\n\n# {name}\n",
                    encoding="utf-8",
                    newline="\n",
                )

            core_dir = repo / ".agents" / "skills" / "aico-core"
            (core_dir / "references").mkdir(parents=True)
            (core_dir / "sub" / "deep").mkdir(parents=True)
            (core_dir / "SKILL.md").write_text(
                "---\nname: aico-core\ndescription: core\n---\n\n# aico-core\n",
                encoding="utf-8",
                newline="\n",
            )
            (core_dir / "references" / "bad.md").write_bytes(b"\x82\xa0bad-ref\n")
            (core_dir / "sub" / "deep" / "SKILL.md").write_bytes(b"\x82\xa0bad-nested\n")

            top_bad = repo / ".agents" / "skills" / "aico-topbad"
            top_bad.mkdir(parents=True)
            (top_bad / "SKILL.md").write_bytes(b"\x82\xa0bad-top\n")

            ctx = AicoContext(
                repo_root=repo,
                management_root=mgmt,
                manifest_path=mgmt / "aico-manifest.json",
                manifest={"tools": ["claude"], "optional_skills": {n: False for n in agents_sync.OPTIONAL_SKILLS}},
            )
            plan = agents_sync.plan_sync(ctx, only="skills", collect_errors=True)
            # Only top-level aico-*/SKILL.md goes to skill_md_errors; aux & nested SKILL.md go to plan.errors without duplication
            self.assertEqual([p for p, _ in plan.skill_md_errors], [".agents/skills/aico-topbad/SKILL.md"])
            self.assertEqual(len(plan.errors), 2, plan.errors)
            self.assertTrue(any(".agents/skills/aico-core/references/bad.md" in e for e in plan.errors), plan.errors)
            self.assertTrue(any(".agents/skills/aico-core/sub/deep/SKILL.md" in e for e in plan.errors), plan.errors)

            # Core SKILL.md symlink: detected, not followed, not overwritten by apply_sync
            target_outside = base / "outside_skill.md"
            target_outside.write_text("# Keep untouched\n", encoding="utf-8", newline="\n")
            (core_dir / "SKILL.md").unlink()
            create_symlink_or_skip(self, core_dir / "SKILL.md", target_outside)
            (mgmt / "custom" / "skills").mkdir(parents=True)
            (mgmt / "custom" / "skills" / "aico-core.md").write_text(
                "<!-- AICO:OVERRIDE:BEGIN -->\noverride\n<!-- AICO:OVERRIDE:END -->\n",
                encoding="utf-8",
                newline="\n",
            )
            plan_sym = agents_sync.plan_sync(ctx, only="skills", collect_errors=True)
            self.assertIn(".agents/skills/aico-core/SKILL.md", [p for p, _ in plan_sym.skill_md_errors])
            self.assertNotIn(core_dir / "SKILL.md", [p for p, _ in plan_sym.writes])
            agents_sync.apply_sync(ctx, only="skills", plan=plan_sym)
            self.assertTrue((core_dir / "SKILL.md").is_symlink())
            self.assertEqual(target_outside.read_text(encoding="utf-8"), "# Keep untouched\n")

    def test_handwritten_agents_ref_detection_boundaries(self) -> None:
        detect = agents_sync._has_handwritten_agents_ref
        positive = (
            "@AGENTS.md",
            "@./AGENTS.md",
            "   @AGENTS.md   \t\r\n",
            "# Header\r\n\r\n@./AGENTS.md\r\n",
            "<!-- comment -->@AGENTS.md\n",
            "<!-- multi\nline -->   @./AGENTS.md\t\n",
            "```md\nfenced\n```\n@AGENTS.md\n",
        )
        for text in positive:
            with self.subTest("positive", text=text):
                self.assertTrue(detect(text), text)

        negative = (
            "",
            "    @AGENTS.md\n",
            "\t@AGENTS.md\n",
            "    @./AGENTS.md\n",
            "See @AGENTS.md for details\n",
            "- @AGENTS.md\n",
            "`@AGENTS.md`\n",
            "<!-- @AGENTS.md -->\n",
            "<!-- multi\n@AGENTS.md\n-->\n",
            "```markdown\n@AGENTS.md\n```\n",
            "~~~\n@./AGENTS.md\n~~~\n",
            "````md\n```\n@AGENTS.md\n````\n",
            "```md\nunclosed fence\n@AGENTS.md\n",
            "~~~\nunclosed tilde\n@./AGENTS.md\n",
            "<!-- comment -->@AGENTS.md extra\n",
        )
        for text in negative:
            with self.subTest("negative", text=text):
                self.assertFalse(detect(text), text)


class TestCliEmitResult(unittest.TestCase):
    def _capture_emit(self, **kwargs) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        with mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            rc = cli.emit_result(**kwargs)
        return rc, out.getvalue(), err.getvalue()

    def test_compact_json_default(self) -> None:
        kwargs = {
            "as_json": True,
            "status": "ok",
            "record_id": "20261211-080653-ticket-test",
            "path": "management/04.tickets/t1/index.md",
            "changed_files": ["a.md", "b.md"],
            "warnings": ["警告メッセージ"],
            "errors": [],
            "data": {"count": 2, "nested": {"ok": True}},
        }
        expected = json.dumps(
            cli.build_json_payload(
                status=kwargs["status"],
                record_id=kwargs["record_id"],
                path=kwargs["path"],
                changed_files=kwargs["changed_files"],
                warnings=kwargs["warnings"],
                errors=kwargs["errors"],
                data=kwargs["data"],
            ),
            ensure_ascii=False,
            separators=(",", ":"),
        )
        for extra in ({}, {"pretty": False}):
            rc, out, err = self._capture_emit(**kwargs, **extra)
            self.assertEqual(rc, cli.EXIT_OK)
            self.assertEqual(err, "")
            self.assertTrue(out.endswith("\n"))
            self.assertEqual(out.count("\n"), 1)
            self.assertEqual(out[:-1], expected)
            self.assertNotIn(": ", out)
            self.assertNotIn(", ", out)

    def test_pretty_json_with_and_without_as_json(self) -> None:
        base_kwargs = {
            "pretty": True,
            "status": "ok",
            "record_id": "rec-1",
            "path": "management/index.md",
            "changed_files": ["management/index.md"],
            "warnings": [],
            "errors": [],
            "data": {"items": [1, 2]},
        }
        expected = json.dumps(
            cli.build_json_payload(
                status=base_kwargs["status"],
                record_id=base_kwargs["record_id"],
                path=base_kwargs["path"],
                changed_files=base_kwargs["changed_files"],
                warnings=base_kwargs["warnings"],
                errors=base_kwargs["errors"],
                data=base_kwargs["data"],
            ),
            ensure_ascii=False,
            indent=2,
        ) + "\n"
        for as_json in (True, False):
            rc, out, err = self._capture_emit(as_json=as_json, **base_kwargs)
            self.assertEqual(rc, cli.EXIT_OK)
            self.assertEqual(err, "")
            self.assertEqual(out, expected)
            self.assertGreater(len(out.splitlines()), 1)

    def test_text_output_with_warnings_and_errors(self) -> None:
        rc_ok, out_ok, err_ok = self._capture_emit(
            as_json=False,
            pretty=False,
            status="ok",
            text="完了しました\n",
            warnings=["注意1"],
        )
        self.assertEqual(rc_ok, cli.EXIT_OK)
        self.assertEqual(out_ok, "完了しました\n")
        self.assertEqual(err_ok, "WARN: 注意1\n")

        rc_err, out_err, err_err = self._capture_emit(
            as_json=False,
            pretty=False,
            status="error",
            text="処理に失敗しました",
            warnings=["注意2"],
            errors=["致命的エラー"],
        )
        self.assertEqual(rc_err, cli.EXIT_ERROR)
        self.assertEqual(out_err, "")
        self.assertEqual(err_err, "処理に失敗しました\nWARN: 注意2\nERROR: 致命的エラー\n")


class TestManifestValidation(unittest.TestCase):
    def _make_manifest(
        self,
        *,
        tools: list[str] | None = None,
        worker_models: dict | None = None,
    ) -> dict:
        default_wm = {
            t: {lvl: {"model": "", "effort": ""} for lvl in manifest.WORKER_LEVELS}
            for t in manifest.ALLOWED_TOOLS
        }
        return {
            "schema_version": 1,
            "aico_version": "0.1.0",
            "source_repository": "",
            "management_root": "management",
            "integration_branch": "main",
            "tools": list(manifest.ALLOWED_TOOLS) if tools is None else tools,
            "worker_models": default_wm if worker_models is None else worker_models,
        }

    def test_worker_models_all_unset_aggregates_single_warning(self) -> None:
        data = self._make_manifest()
        errs, warns = manifest.validate_manifest(data)
        self.assertEqual(errs, [])
        self.assertEqual(len(warns), 1)
        self.assertIn("21 件", warns[0])
        self.assertIn("claude: 6, codex: 6, antigravity: 3, copilot: 6", warns[0])

    def test_worker_models_partial_tools_and_fields_aggregates_only_enabled(self) -> None:
        data = self._make_manifest(tools=["claude", "antigravity"])
        data["worker_models"]["claude"]["high"] = {"model": "claude-opus-4-6", "effort": "high"}
        errs, warns = manifest.validate_manifest(data)
        self.assertEqual(errs, [])
        self.assertEqual(len(warns), 1)
        self.assertIn("7 件", warns[0])
        self.assertIn("claude: 4, antigravity: 3", warns[0])
        self.assertNotIn("codex", warns[0])
        self.assertNotIn("copilot", warns[0])

    def test_worker_models_all_configured_emits_no_warnings(self) -> None:
        wm = {
            t: {
                lvl: {
                    "model": f"{t}-{lvl}",
                    "effort": "high" if t in manifest.EFFORT_SUPPORTED_TOOLS else "",
                }
                for lvl in manifest.WORKER_LEVELS
            }
            for t in manifest.ALLOWED_TOOLS
        }
        data = self._make_manifest(worker_models=wm)
        errs, warns = manifest.validate_manifest(data)
        self.assertEqual(errs, [])
        self.assertEqual(warns, [])

    def test_worker_models_invalid_types_and_missing_keys_report_errors(self) -> None:
        # 1. トップレベル必須キー欠損 (worker_models)
        missing_top = self._make_manifest()
        del missing_top["worker_models"]
        errs1, _ = manifest.validate_manifest(missing_top)
        self.assertTrue(any("worker_models" in e for e in errs1), errs1)

        # 2. worker_models 自体が型不正（オブジェクトでない）
        bad_wm_type = self._make_manifest()
        bad_wm_type["worker_models"] = []
        errs2, _ = manifest.validate_manifest(bad_wm_type)
        self.assertTrue(any("worker_models はオブジェクト" in e for e in errs2), errs2)

        # 3. ツールキー欠損 (worker_models.copilot)
        missing_tool = self._make_manifest()
        del missing_tool["worker_models"]["copilot"]
        errs3, _ = manifest.validate_manifest(missing_tool)
        self.assertTrue(any("worker_models.copilot" in e for e in errs3), errs3)

        # 4. level 内必須キー欠損 (model) と型不正 (effort が int)
        bad_level = self._make_manifest()
        del bad_level["worker_models"]["claude"]["high"]["model"]
        bad_level["worker_models"]["claude"]["high"]["effort"] = 123
        errs4, _ = manifest.validate_manifest(bad_level)
        self.assertTrue(any("worker_models.claude.high.model" in e for e in errs4), errs4)
        self.assertTrue(any("worker_models.claude.high.effort" in e for e in errs4), errs4)


class TestDoctorModeResolutionAndFreshness(unittest.TestCase):
    def test_is_inside_git_worktree(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            non_git = base / "plain"
            non_git.mkdir()
            self.assertFalse(git_utils.is_inside_git_worktree(non_git))

            repo = setup_installed_repo(base / "repo", integration_branch="main", tools="claude")
            self.assertTrue(git_utils.is_inside_git_worktree(repo))
            self.assertTrue(git_utils.is_inside_git_worktree(repo / "management"))

            with mock.patch.object(git_utils, "is_git_available", return_value=False):
                self.assertFalse(git_utils.is_inside_git_worktree(repo))

    def test_resolve_doctor_mode_priorities_and_edge_cases(self) -> None:
        fn = indexes.resolve_doctor_mode

        # Priority 1: explicit CLI mode
        self.assertEqual(
            fn("main", cli_mode="integration", current_branch="feature/x", env={}),
            indexes.DoctorModeResolution("integration", None, "cli", False),
        )
        self.assertEqual(
            fn("main", cli_mode="pr", current_branch=" feature/x ", env={}),
            indexes.DoctorModeResolution("pr", "feature/x", "cli", False),
        )
        # Integration branch on --mode pr excludes current_branch and falls through to CI or None
        self.assertEqual(
            fn("main", cli_mode="pr", current_branch="main", env={}),
            indexes.DoctorModeResolution("pr", None, "cli", False),
        )
        # pull_request_target + --mode pr picks GITHUB_HEAD_REF even when current_branch == integration
        self.assertEqual(
            fn(
                "main",
                cli_mode="pr",
                current_branch="main",
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request_target",
                    "GITHUB_HEAD_REF": " feature/pr-head ",
                    "GITHUB_REF": "refs/heads/main",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/pr-head", "cli", False),
        )
        # Non-refs/heads/ GITHUB_REF (refs/tags/, refs/pull/) or empty after prefix must not be adopted
        self.assertEqual(
            fn(
                "main",
                cli_mode="pr",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_REF": "refs/tags/v1.0.0",
                    "GITHUB_REF_TYPE": "branch",
                    "GITHUB_REF_NAME": "feature/fallback-name",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/fallback-name", "cli", False),
        )
        self.assertEqual(
            fn(
                "main",
                cli_mode="pr",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_REF": "refs/pull/12/merge",
                },
            ),
            indexes.DoctorModeResolution("pr", None, "cli", False),
        )
        self.assertEqual(
            fn(
                "main",
                cli_mode="pr",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_REF": "refs/heads/   ",
                },
            ),
            indexes.DoctorModeResolution("pr", None, "cli", False),
        )
        # GitLab candidates on --mode pr
        self.assertEqual(
            fn(
                "main",
                cli_mode="pr",
                current_branch=None,
                env={
                    "GITLAB_CI": "true",
                    "CI_MERGE_REQUEST_SOURCE_BRANCH_NAME": "feature/mr",
                    "CI_COMMIT_BRANCH": "feature/commit",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/mr", "cli", False),
        )
        self.assertEqual(
            fn(
                "main",
                cli_mode="pr",
                current_branch=None,
                env={
                    "GITLAB_CI": "true",
                    "CI_COMMIT_BRANCH": "feature/commit",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/commit", "cli", False),
        )
        with self.assertRaises(ValueError):
            fn("main", cli_mode="invalid", env={})

        # Priority 2: non-git, invalid manifest, local branch
        self.assertEqual(
            fn("main", current_branch="feature/x", env={}, in_git_worktree=False),
            indexes.DoctorModeResolution("integration", None, "non_git_fallback", False),
        )
        for bad_integ in (None, "", "   ", 123):
            self.assertEqual(
                fn(bad_integ, current_branch="feature/x", env={}),
                indexes.DoctorModeResolution("integration", None, "invalid_manifest_fallback", False),
            )
        self.assertEqual(
            fn("develop", current_branch=" develop ", env={}),
            indexes.DoctorModeResolution("integration", "develop", "git_branch", False),
        )
        self.assertEqual(
            fn("develop", current_branch="feature/a", env={}),
            indexes.DoctorModeResolution("pr", "feature/a", "git_branch", False),
        )

        # Priority 3: GitHub Actions detached HEAD
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "merge_group"},
            ),
            indexes.DoctorModeResolution("pr", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_HEAD_REF": "feature/gh-pr",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/gh-pr", "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_HEAD_REF": "develop",
                },
            ),
            indexes.DoctorModeResolution("pr", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/tags/v0.1.0"},
            ),
            indexes.DoctorModeResolution("integration", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF_TYPE": "tag", "GITHUB_REF_NAME": "v0.1.0"},
            ),
            indexes.DoctorModeResolution("integration", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/develop"},
            ),
            indexes.DoctorModeResolution("integration", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF_TYPE": "branch", "GITHUB_REF_NAME": "develop"},
            ),
            indexes.DoctorModeResolution("integration", None, "github_actions", False),
        )
        # pull_request_target delegates to GITHUB_REF / fallback instead of unconditional pr
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request_target",
                    "GITHUB_REF": "refs/heads/develop",
                    "GITHUB_HEAD_REF": "feature/fork",
                },
            ),
            indexes.DoctorModeResolution("integration", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request_target",
                    "GITHUB_HEAD_REF": "feature/fork",
                },
            ),
            indexes.DoctorModeResolution("integration", None, "detached_fallback", True),
        )
        # 3e cases
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/pull/99/merge"},
            ),
            indexes.DoctorModeResolution("pr", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/feature/topic"},
            ),
            indexes.DoctorModeResolution("pr", "feature/topic", "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/  "},
            ),
            indexes.DoctorModeResolution("integration", None, "detached_fallback", True),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF_TYPE": "branch", "GITHUB_REF_NAME": "feature/name"},
            ),
            indexes.DoctorModeResolution("pr", "feature/name", "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "", "GITHUB_HEAD_REF": "feature/unset-ev"},
            ),
            indexes.DoctorModeResolution("pr", "feature/unset-ev", "github_actions", False),
        )

        # Priority 3: GitLab CI detached HEAD
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={
                    "GITLAB_CI": "true",
                    "CI_PIPELINE_SOURCE": "merge_request_event",
                    "CI_MERGE_REQUEST_SOURCE_BRANCH_NAME": "feature/gl-mr",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/gl-mr", "gitlab_ci", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITLAB_CI": "true", "CI_MERGE_REQUEST_IID": "42"},
            ),
            indexes.DoctorModeResolution("pr", None, "gitlab_ci", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITLAB_CI": "true", "CI_COMMIT_TAG": "v1.2.3"},
            ),
            indexes.DoctorModeResolution("integration", None, "gitlab_ci", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITLAB_CI": "true", "CI_COMMIT_BRANCH": "develop"},
            ),
            indexes.DoctorModeResolution("integration", None, "gitlab_ci", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITLAB_CI": "true", "CI_COMMIT_BRANCH": "feature/gl-br"},
            ),
            indexes.DoctorModeResolution("pr", "feature/gl-br", "gitlab_ci", False),
        )

        # Dual CI flags fall through from GitHub to GitLab when GitHub rules don't match
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITLAB_CI": "true",
                    "CI_COMMIT_BRANCH": "feature/dual",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/dual", "gitlab_ci", False),
        )

        # Standalone CI flags and empty detached HEAD -> Priority 4
        for standalone_env in (
            {},
            {"CI": "true"},
            {"GITHUB_ACTIONS": "true"},
            {"GITLAB_CI": "true"},
        ):
            self.assertEqual(
                fn("develop", current_branch=None, env=standalone_env),
                indexes.DoctorModeResolution("integration", None, "detached_fallback", True),
                standalone_env,
            )

    def test_check_index_freshness_modes_and_backward_compat(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "fresh_repo", integration_branch="develop", tools="claude")
            t_a = json.loads(
                run_script(
                    repo, "create_ticket.py", "--slug", "alpha", "--title", "Alpha", "--json"
                ).stdout
            )["id"]
            t_b = json.loads(
                run_script(
                    repo, "create_ticket.py", "--slug", "beta", "--title", "Beta", "--json"
                ).stdout
            )["id"]
            self.assertEqual(
                run_script(
                    repo, "create_runbook.py", "--slug", "deploy", "--title", "Deploy"
                ).returncode,
                0,
            )
            rb_rec = json.loads(
                run_script(
                    repo,
                    "create_runbook_record.py",
                    "--runbook",
                    "deploy",
                    "--slug",
                    "run1",
                    "--title",
                    "Run1",
                    "--json",
                ).stdout
            )["id"]

            # Move ticket B to status: done (still unarchived)
            b_index = repo / "management" / "04.tickets" / t_b / "index.md"
            self.assertEqual(
                run_script(
                    repo,
                    "update_frontmatter.py",
                    "--file",
                    str(b_index),
                    "--set",
                    "status=done",
                    "--set",
                    "phase=closing",
                    "--set",
                    "phase_status=done",
                    "--force",
                ).returncode,
                0,
            )
            # Create findings so review/index.md drifts for A, B, and Runbook record
            self.assertEqual(
                run_script(
                    repo,
                    "create_review_finding.py",
                    "--target",
                    t_a,
                    "--slug",
                    "f-a",
                    "--title",
                    "Finding A",
                    "--severity",
                    "minor",
                    "--reviewer",
                    "worker",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_script(
                    repo,
                    "create_review_finding.py",
                    "--target",
                    t_b,
                    "--slug",
                    "f-b",
                    "--title",
                    "Finding B",
                    "--severity",
                    "minor",
                    "--reviewer",
                    "worker",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_script(
                    repo,
                    "create_review_finding.py",
                    "--target",
                    f"deploy/{rb_rec}",
                    "--slug",
                    "f-rb",
                    "--title",
                    "Finding RB",
                    "--severity",
                    "minor",
                    "--reviewer",
                    "worker",
                ).returncode,
                0,
            )

            ctx = manifest.resolve_context(
                repo / "management" / "scripts" / "doctor.py",
                str(repo),
            )

            # integration mode checks all global indexes + all review/index.md
            stale_int = indexes.check_index_freshness(ctx, current_branch=None, mode="integration")
            self.assertIn("management/index.md", stale_int)
            self.assertIn("management/04.tickets/index.md", stale_int)
            self.assertIn(f"management/04.tickets/{t_a}/review/index.md", stale_int)
            self.assertIn(f"management/04.tickets/{t_b}/review/index.md", stale_int)
            self.assertIn(f"management/05.runbooks/deploy/records/{rb_rec}/review/index.md", stale_int)

            # pr mode without target_branch skips freshness check
            self.assertEqual(
                indexes.check_index_freshness(ctx, current_branch=None, mode="pr", target_branch=None),
                [],
            )

            # pr mode with target_branch checks only matching ticket's review/index.md
            self.assertEqual(
                indexes.check_index_freshness(
                    ctx, current_branch=None, mode="pr", target_branch=f"feature/{t_a}"
                ),
                [f"management/04.tickets/{t_a}/review/index.md"],
            )
            # Also works for unarchived done ticket matching target_branch
            self.assertEqual(
                indexes.check_index_freshness(
                    ctx, current_branch=None, mode="pr", target_branch=f"feature/{t_b}"
                ),
                [f"management/04.tickets/{t_b}/review/index.md"],
            )

            # Backward compat when mode is omitted
            self.assertEqual(
                indexes.check_index_freshness(ctx, current_branch=f"feature/{t_a}"),
                [f"management/04.tickets/{t_a}/review/index.md"],
            )
            self.assertEqual(
                indexes.check_index_freshness(ctx, current_branch=None),
                stale_int,
            )

            with self.assertRaises(ValueError):
                indexes.check_index_freshness(ctx, current_branch=None, mode="invalid")


_TS = "2026-01-01 00:00:00"
_SYNC_TS = "2030-01-01 00:00:00"
_INVALID_POLICIES = (None, "", " ", "unknown", "PR-ONLY", 123, True, [], {})
_INVALID_BRANCHES = (None, "", " ", " develop", "develop ", "develop\n", 5, True, ["develop"], {})
_SHARED_INDEXES = [
    "management/index.md",
    "management/02.discussions/index.md",
    "management/03.adr/index.md",
    "management/04.tickets/index.md",
    "management/05.runbooks/index.md",
]


def _disc(n: int) -> str:
    return f"20260101-0000{n:02d}-discussion-d{n}"


def _adr(n: int) -> str:
    return f"20260101-0000{n:02d}-adr-a{n}"


def _tkt(n: int) -> str:
    return f"20260101-0000{n:02d}-ticket-t{n}"


def _rbr(n: int) -> str:
    return f"20260101-0000{n:02d}-record-r{n}"


def _make_ctx(root: Path, **manifest_data: object) -> manifest.AicoContext:
    mgmt = root.resolve() / "management"
    mgmt.mkdir(parents=True, exist_ok=True)
    return manifest.AicoContext(
        repo_root=root.resolve(),
        management_root=mgmt,
        manifest_path=mgmt / "aico-manifest.json",
        manifest={"integration_branch": "develop", **manifest_data},
    )


def _record_data(kind: str, record_id: str, **fields: object) -> dict:
    """Minimal frontmatter for one record, overridable by fields."""
    data: dict = {"id": record_id, "title": record_id}
    if kind != "runbook":
        data["status"] = "accepted" if kind == "adr" else "in-progress"
    data.update(created=_TS, updated=_TS)
    if kind == "ticket":
        data.update(phase="planning", phase_status="working", branch=f"feature/{record_id}")
    data.update(fields)
    return data


def _write_record(
    mgmt: Path,
    kind: str,
    record_id: str,
    *,
    archived: bool = False,
    runbook: str = "",
    **fields: object,
) -> Path:
    """Write one record where collect_records() looks for it."""
    sub = ("archived",) if archived else ()
    if kind in ("discussion", "adr"):
        section = "02.discussions" if kind == "discussion" else "03.adr"
        path = mgmt.joinpath(section, *sub, f"{record_id}.md")
    elif kind == "ticket":
        path = mgmt.joinpath("04.tickets", *sub, record_id, "index.md")
    elif kind == "runbook":
        path = mgmt.joinpath("05.runbooks", *sub, record_id, "runbook.md")
    else:
        path = mgmt.joinpath("05.runbooks", runbook, "records", *sub, record_id, "index.md")
        fields = {"runbook": runbook, **fields}
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _record_data(kind, record_id, **fields)
    path.write_text(
        frontmatter.dump_frontmatter(data, f"\n# {record_id}\n"), encoding="utf-8", newline="\n"
    )
    return path


class TestIntegrationPolicyManifest(unittest.TestCase):
    def _template_manifest(self) -> dict:
        path = TEMPLATE_DIR / "management" / "aico-manifest.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def test_resolve_integration_policy_default_and_allowed_values(self) -> None:
        for strict in (True, False):
            self.assertEqual(manifest.resolve_integration_policy({}, strict=strict), "local-update")
            for value in ("local-update", "pr-only"):
                self.assertEqual(
                    manifest.resolve_integration_policy({"integration_policy": value}, strict=strict),
                    value,
                )

    def test_resolve_integration_policy_invalid_values(self) -> None:
        for value in _INVALID_POLICIES:
            with self.subTest(value=value):
                data = {"integration_policy": value}
                with self.assertRaises(AicoError) as cm:
                    manifest.resolve_integration_policy(data)
                message = str(cm.exception)
                for expected in (
                    "local-update",
                    "pr-only",
                    "management/aico-manifest.json を修正する",
                    "tools/aico init --integration-policy <local-update|pr-only>",
                ):
                    self.assertIn(expected, message)
                self.assertEqual(
                    manifest.resolve_integration_policy(data, strict=False), "local-update"
                )

    def test_validate_integration_policy_and_manifest(self) -> None:
        base = self._template_manifest()
        base.pop("integration_policy", None)
        self.assertEqual(manifest.validate_manifest(base)[0], [])
        for value in ("local-update", "pr-only"):
            self.assertEqual(manifest.validate_integration_policy(value), [])
            self.assertEqual(
                manifest.validate_manifest({**base, "integration_policy": value})[0], []
            )
        for value in _INVALID_POLICIES:
            with self.subTest(value=value):
                errs = manifest.validate_integration_policy(value)
                self.assertEqual(len(errs), 1, errs)
                self.assertIn("integration_policy", errs[0])
                errors, _ = manifest.validate_manifest({**base, "integration_policy": value})
                self.assertEqual(errors, errs)

    def test_with_integration_policy_key_order_and_no_mutation(self) -> None:
        cases = (
            (
                "insert_after_branch",
                {"a": 1, "integration_branch": "develop", "z": 2},
                ["a", "integration_branch", "integration_policy", "z"],
            ),
            ("append_without_branch", {"a": 1, "z": 2}, ["a", "z", "integration_policy"]),
            (
                "update_in_place",
                {"integration_policy": "local-update", "a": 1, "integration_branch": "develop"},
                ["integration_policy", "a", "integration_branch"],
            ),
        )
        for name, data, keys in cases:
            with self.subTest(name):
                before = list(data.items())
                result = manifest.with_integration_policy(data, "pr-only")
                self.assertEqual(list(result), keys)
                self.assertEqual(result["integration_policy"], "pr-only")
                for key, value in before:
                    if key != "integration_policy":
                        self.assertEqual(result[key], value)
                self.assertIsNot(result, data)
                self.assertEqual(list(data.items()), before)

    def test_integration_branch_name(self) -> None:
        self.assertEqual(manifest.validate_integration_branch("develop"), [])
        self.assertEqual(manifest.resolve_integration_branch({"integration_branch": "develop"}), "develop")

        base = self._template_manifest()
        del base["integration_branch"]
        for data in ({}, *({"integration_branch": value} for value in _INVALID_BRANCHES)):
            with self.subTest(data=data):
                errs = manifest.validate_integration_branch(data.get("integration_branch"))
                self.assertEqual(len(errs), 1, errs)
                self.assertIn("integration_branch", errs[0])
                with self.assertRaises(AicoError) as cm:
                    manifest.resolve_integration_branch(data)
                for expected in (
                    errs[0],
                    "management/aico-manifest.json を修正するか、",
                    "tools/aico init --integration-branch <ブランチ名> を実行してください",
                ):
                    self.assertIn(expected, str(cm.exception))
                # reported once, even if the key itself is missing
                self.assertEqual(manifest.validate_manifest({**base, **data})[0], errs)

    def test_unreadable_manifest_error_names_the_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "aico-manifest.json"
            for raw in (b"{", '{"a": "日本語"}'.encode("cp932")):
                with self.subTest(raw=raw):
                    path.write_bytes(raw)
                    with self.assertRaises(AicoError) as cm:
                        manifest.load_manifest_raw(path)
                    self.assertIn(str(path), str(cm.exception))

    def test_template_manifest_has_default_policy_after_branch(self) -> None:
        data = self._template_manifest()
        keys = list(data)
        self.assertEqual(keys[keys.index("integration_branch") + 1], "integration_policy")
        self.assertEqual(data["integration_policy"], "local-update")


class TestIntegrationPolicyGuards(unittest.TestCase):
    def _assert_pr_only_rejected(self, func) -> None:
        with self.assertRaises(AicoError) as cm:
            func()
        message = str(cm.exception)
        self.assertIn("pr-only", message)
        self.assertIn("'develop'", message)
        self.assertNotIn("--allow-non-integration", message)

    def test_guards_by_policy_and_head_state(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = init_git_repo(Path(td) / "repo")
            plain = Path(td) / "plain"
            plain.mkdir()
            require = validation.require_integration_branch
            pr_guard = validation.require_non_integration_in_pr_only

            # (state, repo, checkout args, current branch)
            states = (
                ("integration", repo, ("checkout", "-q", "develop"), "develop"),
                ("working", repo, ("checkout", "-q", "-b", "feature/x"), "feature/x"),
                ("detached", repo, ("checkout", "-q", "--detach"), None),
                ("non_git", plain, None, None),
            )
            for state, root, checkout, current in states:
                if checkout:
                    git(root, *checkout)
                local = _make_ctx(root)
                pr = _make_ctx(root, integration_policy="pr-only")

                with self.subTest(state=state, policy="local-update"):
                    self.assertIsNone(pr_guard(local))
                    if state == "integration":
                        self.assertEqual(require(local), "develop")
                    else:
                        with self.assertRaises(AicoError) as cm:
                            require(local)
                        self.assertIn("--allow-non-integration", str(cm.exception))
                        # scripts without that option must not suggest it
                        with self.assertRaises(AicoError) as cm:
                            require(local, accepts_override=False)
                        self.assertNotIn("--allow-non-integration", str(cm.exception))
                        self.assertIn("'develop' へ切り替えて", str(cm.exception))
                    self.assertEqual(require(local, allow_non_integration=True), current)

                with self.subTest(state=state, policy="pr-only"):
                    calls = (
                        lambda: require(pr),
                        lambda: require(pr, allow_non_integration=True),
                        lambda: pr_guard(pr),
                    )
                    for call in calls:
                        if state == "working":
                            self.assertEqual(call(), current)
                        else:
                            self._assert_pr_only_rejected(call)

            # Without a usable integration_branch the branch cannot be judged, so every branch is refused
            for checkout in (("develop",), ("feature/x",), ("--detach", "develop")):
                git(repo, "checkout", "-q", *checkout)
                for policy in ("local-update", "pr-only"):
                    contexts = [_make_ctx(repo, integration_policy=policy)]
                    del contexts[0].manifest["integration_branch"]
                    contexts += [
                        _make_ctx(repo, integration_policy=policy, integration_branch=value)
                        for value in _INVALID_BRANCHES
                    ]
                    for ctx in contexts:
                        value = ctx.manifest.get("integration_branch", "(missing)")
                        for name, call in (
                            ("require", lambda: require(ctx)),
                            ("require+allow", lambda: require(ctx, allow_non_integration=True)),
                            ("require, no override", lambda: require(ctx, accepts_override=False)),
                            ("pr_guard", lambda: pr_guard(ctx)),
                        ):
                            with self.subTest(checkout=checkout, policy=policy, value=value, guard=name):
                                if name == "pr_guard" and policy == "local-update":
                                    self.assertIsNone(call())  # does not use the name
                                    continue
                                with self.assertRaises(AicoError) as cm:
                                    call()
                                self.assertIn(manifest.INTEGRATION_BRANCH_REMEDIATION, str(cm.exception))
                                self.assertNotIn("--allow-non-integration", str(cm.exception))

    def test_sync_bidirectional_ref_by_policy(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pr = _make_ctx(Path(td), integration_policy="pr-only")
            local = _make_ctx(Path(td), integration_policy="local-update")
            mgmt = pr.management_root
            _write_record(mgmt, "ticket", _tkt(1))
            parent = _write_record(mgmt, "ticket", _tkt(2))
            disc = _write_record(mgmt, "discussion", _disc(1))

            def sync(ctx, key: str, target: str):
                return validation.sync_bidirectional_ref(
                    ctx,
                    source_kind="ticket",
                    source_id=_tkt(1),
                    key=key,
                    added_ids=[target],
                    removed_ids=[],
                    timestamp=_SYNC_TS,
                )

            before = snapshot_tree(mgmt)
            self.assertEqual(sync(pr, "parent", _tkt(2)), [])
            self.assertEqual(sync(pr, "discussions", _disc(1)), [])
            for name, key, target in (
                ("missing", "discussions", _disc(9)),
                ("wrong_kind", "discussions", _tkt(2)),
                ("self_parent", "parent", _tkt(1)),
                ("self_child", "children", _tkt(1)),
            ):
                for ctx in (pr, local):
                    with self.subTest(name, policy=ctx.manifest["integration_policy"]):
                        with self.assertRaises(AicoError):
                            sync(ctx, key, target)
            self.assertEqual(snapshot_tree(mgmt), before)

            originals = {path: path.read_text(encoding="utf-8") for path in (parent, disc)}
            self.assertEqual(sync(local, "parent", _tkt(2)), [parent])
            self.assertEqual(sync(local, "discussions", _disc(1)), [disc])
            # writing back to a ticket keeps its updated, so that the working branch merges cleanly
            for path, key, updated in ((parent, "children", _TS), (disc, "tickets", _SYNC_TS)):
                data, _ = frontmatter.parse_frontmatter(path.read_text(encoding="utf-8"))
                self.assertEqual(data[key], [_tkt(1)])
                self.assertEqual(data["updated"], updated)

            for key, target in (("parent", _tkt(2)), ("discussions", _disc(1))):
                validation.sync_bidirectional_ref(
                    local,
                    source_kind="ticket",
                    source_id=_tkt(1),
                    key=key,
                    added_ids=[],
                    removed_ids=[target],
                    timestamp="2030-02-02 00:00:00",
                )
            for path, key, updated in ((parent, "children", _TS), (disc, "tickets", "2030-02-02 00:00:00")):
                self.assertEqual(
                    path.read_text(encoding="utf-8"),
                    originals[path]
                    .replace(f"updated: {_TS}", f"updated: {updated}")
                    .replace("---\n\n", f"{key}: []\n---\n\n"),
                )

    def test_determine_next_skill_closed_tickets_under_pr_only(self) -> None:
        for status, skill in (("done", "aico-ticket-close"), ("cancelled", "aico-ticket-cancel")):
            ticket = {
                "status": status,
                "phase": "closing",
                "phase_status": "done",
                "branch": "feature/t",
            }
            for current in ("develop", "feature/t", "chore/other", None):
                for reflected in (True, False):
                    with self.subTest(status=status, current=current, reflected=reflected):
                        action, _ = validation.determine_next_skill(
                            ticket,
                            current_branch=current,
                            integration_branch="develop",
                            index_reflected=reflected,
                            integration_policy="pr-only",
                        )
                        self.assertEqual(action, "none" if current == "develop" else skill)

    def test_determine_next_skill_default_and_active_tickets(self) -> None:
        def decide(ticket, current, **kwargs):
            return validation.determine_next_skill(
                ticket, current_branch=current, integration_branch="develop", **kwargs
            )

        tickets: list = [None, {"status": "open", "phase": "drafting", "phase_status": "working"}]
        tickets += [
            {"status": "in-progress", "phase": phase, "phase_status": phase_status}
            for phase in validation.PHASES
            for phase_status in validation.PHASE_STATUSES
        ]
        for ticket in tickets:
            for current in ("develop", "feature/t", None):
                with self.subTest(ticket=ticket, current=current):
                    expected = decide(ticket, current, integration_policy="local-update")
                    self.assertEqual(decide(ticket, current, integration_policy="pr-only"), expected)
                    self.assertEqual(decide(ticket, current), expected)

        # Omitted argument keeps the local-update table for closed tickets
        for status, skill in (("done", "aico-ticket-close"), ("cancelled", "aico-ticket-cancel")):
            ticket = {"status": status, "phase": "closing", "phase_status": "done"}
            with self.subTest(status=status):
                self.assertEqual(decide(ticket, "develop")[0], "none")
                self.assertEqual(decide(ticket, "develop", index_reflected=False)[0], skill)
                self.assertEqual(decide(ticket, "feature/t")[0], skill)


class TestReferences(unittest.TestCase):
    def _rec(
        self,
        kind: str,
        record_id: str,
        *,
        runbook: str | None = None,
        archived: bool = False,
        **fields: object,
    ) -> validation.RecordInfo:
        """In-memory record, so that broken values reach the library unchanged."""
        path = Path(record_id)
        return validation.RecordInfo(
            kind=kind,
            record_id=record_id,
            path=path,
            container_path=path,
            archived=archived,
            data=_record_data(kind, record_id, **fields),
            body="",
            runbook_slug=runbook,
        )

    def test_canonical_record_key(self) -> None:
        self.assertEqual(
            references.canonical_record_key(
                self._rec("runbook_record", _rbr(1), runbook="deploy")
            ),
            ("runbook_record", f"deploy/{_rbr(1)}"),
        )
        for kind, record_id in (
            ("discussion", _disc(1)),
            ("adr", _adr(1)),
            ("ticket", _tkt(1)),
            ("runbook", "deploy"),
        ):
            with self.subTest(kind):
                self.assertEqual(
                    references.canonical_record_key(self._rec(kind, record_id)), (kind, record_id)
                )

    def test_all_reference_kinds_resolve_both_directions(self) -> None:
        rb_id = f"deploy/{_rbr(1)}"
        records = [
            # each pair is written on one side only
            self._rec("ticket", _tkt(1)),
            self._rec("ticket", _tkt(2), parent=_tkt(1)),
            self._rec("ticket", _tkt(3), children=[_tkt(4)]),
            self._rec("ticket", _tkt(4)),
            self._rec("ticket", _tkt(5), discussions=[_disc(1)], adrs=[_adr(1)]),
            self._rec("discussion", _disc(1)),
            self._rec("discussion", _disc(2), tickets=[_tkt(6)], adrs=[_adr(2)]),
            self._rec("ticket", _tkt(6)),
            self._rec("adr", _adr(1)),
            self._rec("adr", _adr(2)),
            self._rec("adr", _adr(3), discussions=[_disc(3)], tickets=[_tkt(7)]),
            self._rec("discussion", _disc(3)),
            self._rec("ticket", _tkt(7)),
            self._rec("adr", _adr(5), superseded_by=_adr(4)),
            self._rec("adr", _adr(6), superseded_by=_adr(4)),
            self._rec("adr", _adr(4)),
            self._rec("runbook_record", _rbr(1), runbook="deploy", followups=[_tkt(7), _disc(3)]),
        ]
        index = references.build_relations_index(records)

        def get(kind: str, record_id: str):
            found = references.get_record_relations(index, kind, record_id)
            self.assertIsNotNone(found, (kind, record_id))
            return found

        # (kind, id, attribute, value, derived from other records)
        expected = (
            ("ticket", _tkt(1), "children", (_tkt(2),), True),
            ("ticket", _tkt(2), "parent", _tkt(1), False),
            ("ticket", _tkt(3), "children", (_tkt(4),), False),
            ("ticket", _tkt(4), "parent", _tkt(3), True),
            ("ticket", _tkt(5), "discussions", (_disc(1),), False),
            ("discussion", _disc(1), "tickets", (_tkt(5),), True),
            ("ticket", _tkt(5), "adrs", (_adr(1),), False),
            ("adr", _adr(1), "tickets", (_tkt(5),), True),
            ("discussion", _disc(2), "tickets", (_tkt(6),), False),
            ("ticket", _tkt(6), "discussions", (_disc(2),), True),
            ("discussion", _disc(2), "adrs", (_adr(2),), False),
            ("adr", _adr(2), "discussions", (_disc(2),), True),
            ("adr", _adr(3), "discussions", (_disc(3),), False),
            ("discussion", _disc(3), "adrs", (_adr(3),), True),
            ("adr", _adr(3), "tickets", (_tkt(7),), False),
            ("ticket", _tkt(7), "adrs", (_adr(3),), True),
            ("adr", _adr(5), "superseded_by", _adr(4), False),
            ("adr", _adr(4), "supersedes", (_adr(5), _adr(6)), True),
            ("runbook_record", rb_id, "followups", (_disc(3), _tkt(7)), False),
            ("ticket", _tkt(7), "followup_from", (rb_id,), True),
            ("discussion", _disc(3), "followup_from", (rb_id,), True),
        )
        for kind, record_id, attr, value, derived in expected:
            with self.subTest(kind=kind, record=record_id, attr=attr):
                relations = get(kind, record_id)
                self.assertEqual(getattr(relations, attr), value)
                if derived:
                    as_tuple = value if isinstance(value, tuple) else (value,)
                    self.assertEqual(relations.backlinks.get(attr), as_tuple)
                else:
                    self.assertNotIn(attr, relations.backlinks)
        for key, relations in index.items():
            with self.subTest(backlinks=key):
                self.assertTrue(set(relations.backlinks) <= set(references.BACKLINK_KEYS))
                self.assertTrue(all(relations.backlinks.values()), relations.backlinks)
        self.assertEqual(get("ticket", _tkt(2)).backlinks, {})

    def test_mixed_records_are_deduplicated_sorted_and_order_independent(self) -> None:
        records = [
            self._rec("discussion", _disc(1), tickets=[_tkt(3), _tkt(1)]),
            self._rec("ticket", _tkt(3), discussions=[_disc(1)]),
            self._rec("ticket", _tkt(2), discussions=[_disc(1)], parent=_tkt(1)),
            self._rec("ticket", _tkt(1), children=[_tkt(3), _tkt(2)]),
        ]
        index = references.build_relations_index(records)
        disc = index[("discussion", _disc(1))]
        self.assertEqual(disc.tickets, (_tkt(1), _tkt(2), _tkt(3)))
        self.assertEqual(disc.backlinks, {"tickets": (_tkt(2),)})
        parent = index[("ticket", _tkt(1))]
        self.assertEqual(parent.children, (_tkt(2), _tkt(3)))
        self.assertEqual(parent.discussions, (_disc(1),))
        self.assertEqual(parent.backlinks, {"discussions": (_disc(1),)})
        for order in (records[::-1], records[2:] + records[:2]):
            self.assertEqual(references.build_relations_index(iter(order)), index)

    def test_multiple_parent_conflicts(self) -> None:
        records = [
            # own parent wins even though another candidate sorts first
            self._rec("ticket", _tkt(1), children=[_tkt(5)]),
            self._rec("ticket", _tkt(3)),
            self._rec("ticket", _tkt(5), parent=_tkt(3)),
            # without own parent the first derived candidate wins
            self._rec("ticket", _tkt(8), children=[_tkt(6)]),
            self._rec("ticket", _tkt(7), children=[_tkt(6)]),
            self._rec("ticket", _tkt(6)),
        ]
        for order in (records, records[::-1]):
            index = references.build_relations_index(order)
            own = index[("ticket", _tkt(5))]
            self.assertEqual(own.parent, _tkt(3))
            self.assertEqual(own.backlinks["parent"], (_tkt(1),))
            derived = index[("ticket", _tkt(6))]
            self.assertEqual(derived.parent, _tkt(7))
            self.assertEqual(derived.backlinks["parent"], (_tkt(7), _tkt(8)))

    def test_followup_from_is_limited_to_discussion_and_ticket(self) -> None:
        records = [
            self._rec("ticket", _tkt(1)),
            self._rec("discussion", _disc(1)),
            self._rec("adr", _adr(1)),
            self._rec("runbook", "deploy"),
            self._rec("runbook_record", _rbr(2), runbook="deploy"),
            self._rec(
                "runbook_record",
                _rbr(1),
                runbook="deploy",
                followups=[_adr(1), "deploy", _rbr(2), f"deploy/{_rbr(2)}", _tkt(1), _disc(1)],
            ),
        ]
        index = references.build_relations_index(records)
        followed = {key for key, rel in index.items() if rel.followup_from}
        self.assertEqual(followed, {("ticket", _tkt(1)), ("discussion", _disc(1))})
        self.assertEqual(validation.FOLLOWUP_KINDS, ("discussion", "ticket"))
        (edge,) = (e for e in references._BACKLINK_EDGES if e[1] == "followups")
        self.assertIs(edge[2], validation.FOLLOWUP_KINDS)

    def test_broken_references_do_not_crash(self) -> None:
        missing = _tkt(99)
        records = [
            self._rec(
                "ticket",
                _tkt(1),
                parent=123,
                children=["", "   ", None, 5, {"a": 1}, ["x"], missing],
                discussions="not-a-list",
                adrs=None,
            ),
            self._rec("ticket", _tkt(2), parent="   ", children={"a": 1}),
            self._rec("adr", _adr(1), superseded_by=["x"], tickets=[""], discussions=7),
            self._rec("discussion", _disc(1), tickets=missing, adrs=[False]),
            self._rec("runbook_record", _rbr(1), runbook="deploy", followups=[None, "", missing]),
        ]
        index = references.build_relations_index(records)
        self.assertEqual(len(index), len(records))
        # forward IDs are kept even when the target does not exist; other junk is dropped
        ticket = index[("ticket", _tkt(1))]
        self.assertEqual(ticket.children, (missing,))
        self.assertIsNone(ticket.parent)
        self.assertEqual((ticket.discussions, ticket.adrs), ((), ()))
        self.assertIsNone(index[("ticket", _tkt(2))].parent)
        self.assertEqual(index[("ticket", _tkt(2))].children, ())
        adr = index[("adr", _adr(1))]
        self.assertIsNone(adr.superseded_by)
        self.assertEqual((adr.tickets, adr.discussions), ((), ()))
        self.assertTrue(all(not rel.backlinks for rel in index.values()), index)

    def test_load_relations_index_runbook_keys_and_archived(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            mgmt = Path(td) / "management"
            _write_record(mgmt, "ticket", _tkt(1))
            _write_record(mgmt, "discussion", _disc(1), archived=True, tickets=[_tkt(1)])
            _write_record(mgmt, "ticket", _tkt(2))
            for runbook, followup in (("deploy", _tkt(1)), ("backup", _tkt(2))):
                _write_record(mgmt, "runbook", runbook)
                _write_record(
                    mgmt, "runbook_record", _rbr(1), runbook=runbook, followups=[followup]
                )

            index = references.load_relations_index(mgmt)  # archived included by default
            self.assertEqual(index, references.load_relations_index(mgmt, include_archived=True))
            get = references.get_record_relations
            for runbook, followup in (("deploy", _tkt(1)), ("backup", _tkt(2))):
                qualified = f"{runbook}/{_rbr(1)}"
                record = get(index, "runbook_record", qualified)
                self.assertEqual(record.followups, (followup,))
                self.assertEqual((record.record_id, record.canonical_id), (_rbr(1), qualified))
                self.assertEqual(get(index, "ticket", followup).followup_from, (qualified,))
            self.assertIsNone(get(index, "runbook_record", _rbr(1)))
            self.assertTrue(get(index, "discussion", _disc(1)).archived)
            self.assertFalse(get(index, "ticket", _tkt(1)).archived)
            self.assertEqual(get(index, "ticket", _tkt(1)).discussions, (_disc(1),))

            active = references.load_relations_index(mgmt, include_archived=False)
            self.assertIsNone(get(active, "discussion", _disc(1)))
            self.assertEqual(get(active, "ticket", _tkt(1)).discussions, ())

    def test_sync_all_completes_eight_directions_and_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ctx = _make_ctx(Path(td))
            mgmt = ctx.management_root

            def write(kind: str, record_id: str, **fields: object) -> Path:
                return _write_record(mgmt, kind, record_id, **fields)

            # sources hold one side only
            write("ticket", _tkt(1), parent=_tkt(11))
            write("ticket", _tkt(2), children=[_tkt(12)])
            write("ticket", _tkt(3), discussions=[_disc(11)])
            write("discussion", _disc(1), tickets=[_tkt(13)])
            write("discussion", _disc(2), adrs=[_adr(11)])
            write("adr", _adr(1), discussions=[_disc(12)])
            write("adr", _adr(2), tickets=[_tkt(14)])
            write("ticket", _tkt(4), adrs=[_adr(12)])
            # (destination, key, expected value)
            destinations = (
                (write("ticket", _tkt(11)), "children", [_tkt(1)]),
                (write("ticket", _tkt(12)), "parent", _tkt(2)),
                (write("discussion", _disc(11)), "tickets", [_tkt(3)]),
                (write("ticket", _tkt(13)), "discussions", [_disc(1)]),
                (write("adr", _adr(11)), "discussions", [_disc(2)]),
                (write("discussion", _disc(12)), "adrs", [_adr(1)]),
                (write("ticket", _tkt(14)), "adrs", [_adr(2)]),
                (write("adr", _adr(12)), "tickets", [_tkt(4)]),
            )
            # single-direction keys are never completed
            write("adr", _adr(3), superseded_by=_adr(4))
            write("adr", _adr(4))
            write("ticket", _tkt(5))
            write("runbook", "deploy")
            write("runbook_record", _rbr(1), runbook="deploy", followups=[_tkt(5)])

            changed_paths = sorted(p.relative_to(ctx.repo_root).as_posix() for p, _, _ in destinations)
            before = snapshot_tree(ctx.repo_root)

            dry = references.sync_all_bidirectional_refs(ctx, timestamp=_SYNC_TS, dry_run=True)
            self.assertEqual(dry, changed_paths)
            self.assertEqual(snapshot_tree(ctx.repo_root), before)

            done = references.sync_all_bidirectional_refs(ctx, timestamp=_SYNC_TS)
            self.assertEqual(done, changed_paths)
            after = snapshot_tree(ctx.repo_root)
            self.assertEqual(
                sorted(p for p in after if after[p] != before.get(p)), changed_paths
            )
            for path, key, value in destinations:
                with self.subTest(destination=path.relative_to(mgmt).as_posix()):
                    data, _ = frontmatter.parse_frontmatter(path.read_text(encoding="utf-8"))
                    self.assertEqual(data[key], value)
                    self.assertEqual(data["updated"], _TS if path.name == "index.md" else _SYNC_TS)
                    self.assertEqual(data["created"], _TS)

            self.assertEqual(references.sync_all_bidirectional_refs(ctx, timestamp=_SYNC_TS), [])
            self.assertEqual(snapshot_tree(ctx.repo_root), after)

    def test_sync_all_covers_archived_and_appends_in_id_order(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ctx = _make_ctx(Path(td))
            mgmt = ctx.management_root
            # existing elements are in descending order on purpose
            parent = _write_record(mgmt, "ticket", _tkt(1), children=[_tkt(9), _tkt(2)])
            _write_record(mgmt, "ticket", _tkt(9), parent=_tkt(1))
            _write_record(mgmt, "ticket", _tkt(2), parent=_tkt(1))
            _write_record(mgmt, "ticket", _tkt(5), parent=_tkt(1))
            _write_record(mgmt, "ticket", _tkt(3), parent=_tkt(1), archived=True)
            disc = _write_record(mgmt, "discussion", _disc(1), archived=True)
            adr = _write_record(mgmt, "adr", _adr(1), archived=True, discussions=[_disc(1)])
            _write_record(mgmt, "ticket", _tkt(4), discussions=[_disc(1)])

            changed = references.sync_all_bidirectional_refs(ctx, timestamp=_SYNC_TS)
            self.assertEqual(
                changed,
                sorted(p.relative_to(ctx.repo_root).as_posix() for p in (parent, disc)),
            )
            self.assertTrue(adr.is_file())

            def data_of(path: Path) -> dict:
                return frontmatter.parse_frontmatter(path.read_text(encoding="utf-8"))[0]

            self.assertEqual(
                data_of(parent)["children"], [_tkt(9), _tkt(2), _tkt(3), _tkt(5)]
            )
            self.assertEqual(data_of(disc)["tickets"], [_tkt(4)])
            self.assertEqual(data_of(disc)["adrs"], [_adr(1)])
            self.assertEqual(data_of(disc)["updated"], _SYNC_TS)

    def test_sync_all_fails_closed_and_lists_every_error(self) -> None:
        # each case: records to write, and IDs that the error message has to name
        cases = {
            "missing": ([("ticket", _tkt(1), {"discussions": [_disc(99)]})], (_disc(99),)),
            "wrong_kind": (
                [("ticket", _tkt(1), {"discussions": [_adr(1)]}), ("adr", _adr(1), {})],
                (_adr(1),),
            ),
            "self_parent": ([("ticket", _tkt(1), {"parent": _tkt(1)})], (_tkt(1),)),
            "self_child": ([("ticket", _tkt(2), {"children": [_tkt(2)]})], (_tkt(2),)),
            "children_conflict": (
                [
                    ("ticket", _tkt(3), {"children": [_tkt(5)]}),
                    ("ticket", _tkt(4), {"children": [_tkt(5)]}),
                    ("ticket", _tkt(5), {}),
                ],
                (_tkt(3), _tkt(4), _tkt(5)),
            ),
            "parent_children_mismatch": (
                [
                    ("ticket", _tkt(6), {}),
                    ("ticket", _tkt(7), {"children": [_tkt(8)]}),
                    ("ticket", _tkt(8), {"parent": _tkt(6)}),
                ],
                (_tkt(6), _tkt(7), _tkt(8)),
            ),
            # taken for an empty value, these would be overwritten by the completion
            "malformed_list": (
                [
                    ("discussion", _disc(60), {"tickets": "some-text"}),
                    ("ticket", _tkt(60), {"discussions": [_disc(60)]}),
                ],
                (_disc(60), "some-text"),
            ),
            "malformed_scalar": (
                [
                    ("ticket", _tkt(61), {"parent": [_tkt(62)]}),
                    ("ticket", _tkt(62), {"children": [_tkt(61)]}),
                ],
                (_tkt(61), "parent"),
            ),
        }
        # every error at once (ticket 1 carries three of them)
        cases["all_at_once"] = (
            [
                ("ticket", _tkt(1), {"discussions": [_disc(99), _adr(1)], "parent": _tkt(1)}),
                ("adr", _adr(1), {}),
                *cases["self_child"][0],
                *cases["children_conflict"][0],
                *cases["parent_children_mismatch"][0],
                *cases["malformed_list"][0],
            ],
            (),
        )

        for name, (specs, named) in cases.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as td:
                ctx = _make_ctx(Path(td))
                mgmt = ctx.management_root
                # a valid one-sided pair that must not be completed either
                _write_record(mgmt, "discussion", _disc(50), tickets=[_tkt(50)])
                _write_record(mgmt, "ticket", _tkt(50))
                for kind, record_id, fields in specs:
                    _write_record(mgmt, kind, record_id, **fields)
                before = snapshot_tree(ctx.repo_root)
                for dry_run in (True, False):
                    with self.assertRaises(AicoError) as cm:
                        references.sync_all_bidirectional_refs(
                            ctx, timestamp=_SYNC_TS, dry_run=dry_run
                        )
                    message = str(cm.exception)
                    for record_id in named:
                        self.assertIn(record_id, message)
                    if name == "all_at_once":
                        self._assert_every_error_listed(message)
                self.assertEqual(snapshot_tree(ctx.repo_root), before)

    def _assert_every_error_listed(self, message: str) -> None:
        """Each problem of the combined case needs a line of its own."""
        lines = message.splitlines()
        # minimum occurrences of IDs that one line has to carry
        for label, wanted in (
            ("missing", {_tkt(1): 1, _disc(99): 1}),
            ("wrong_kind", {_tkt(1): 1, _adr(1): 1}),
            ("self_parent", {_tkt(1): 2}),
            ("self_child", {_tkt(2): 2}),
            ("children_conflict", {_tkt(3): 1, _tkt(4): 1, _tkt(5): 1}),
            ("parent_children_mismatch", {_tkt(6): 1, _tkt(7): 1, _tkt(8): 1}),
            ("malformed_list", {_disc(60): 1, "some-text": 1}),
        ):
            self.assertTrue(
                any(all(line.count(i) >= n for i, n in wanted.items()) for line in lines),
                f"{label} が列挙されていない:\n{message}",
            )

    def test_dependency_is_one_way(self) -> None:
        def imported_names(module: str) -> set[str]:
            tree = ast.parse((SCRIPTS_LIB_ROOT / "_lib" / module).read_text(encoding="utf-8"))
            names: set[str] = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    names.update((node.module or "").split("."))
                    names.update(alias.name for alias in node.names)
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        names.update(alias.name.split("."))
            return names

        self.assertIn("validation", imported_names("references.py"))
        self.assertNotIn("references", imported_names("validation.py"))


class TestPrOnlyIndexes(unittest.TestCase):
    def _install_indexes(self, root: Path, **manifest_data: object) -> manifest.AicoContext:
        """Copy only the 5 shared index templates (no installer run needed)."""
        ctx = _make_ctx(root, **manifest_data)
        for rel in _SHARED_INDEXES:
            dst = ctx.repo_root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(TEMPLATE_DIR / rel, dst)
        return ctx

    def _add_review(self, record_dir: Path, finding_id: str) -> None:
        """Write a finding plus a review/index.md that does not list it yet."""
        findings = record_dir / "review" / "findings"
        findings.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(
            TEMPLATE_DIR / "management" / "templates" / "review-index.md",
            record_dir / "review" / "index.md",
        )
        data = {
            "id": finding_id,
            "title": finding_id,
            "status": "open",
            "created": _TS,
            "updated": _TS,
            "severity": "minor",
            "reviewer": "worker",
        }
        (findings / f"{finding_id}.md").write_text(
            frontmatter.dump_frontmatter(data, "\n# f\n"), encoding="utf-8", newline="\n"
        )

    def _populate(self, mgmt: Path) -> dict[str, Path]:
        _write_record(mgmt, "discussion", _disc(1))
        _write_record(mgmt, "adr", _adr(1))
        _write_record(mgmt, "runbook", "deploy")
        records = {
            "a": _write_record(mgmt, "ticket", _tkt(1), branch="feature/a"),
            "b": _write_record(
                mgmt,
                "ticket",
                _tkt(2),
                branch="feature/b",
                status="done",
                phase="closing",
                phase_status="done",
            ),
            "rb": _write_record(mgmt, "runbook_record", _rbr(1), runbook="deploy"),
        }
        for key, path in records.items():
            self._add_review(path.parent, f"finding-{key}")
        return records

    def test_static_notices_match_spec(self) -> None:
        doc = (REPO_ROOT / "docs" / "03.spec" / "02.records-and-templates.md").read_text(
            encoding="utf-8"
        )
        doc = "\n".join(doc.splitlines())
        for name in (
            "PR_ONLY_DASHBOARD_SUMMARY",
            "PR_ONLY_DASHBOARD_ACTIVE_TICKETS",
            "PR_ONLY_SECTION_LIST",
        ):
            with self.subTest(name):
                found = re.search(rf"^#### `{name}`[^\n]*\n\n```markdown\n(.*?)\n```$", doc, re.M | re.S)
                self.assertIsNotNone(found, name)
                self.assertEqual(getattr(indexes, name), found.group(1))

    def test_rebuild_indexes_pr_only_and_back(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pr = self._install_indexes(Path(td), integration_policy="pr-only")
            local = dataclasses.replace(
                pr, manifest={**pr.manifest, "integration_policy": "local-update"}
            )
            mgmt = pr.management_root
            dashboard = mgmt / "index.md"
            handwritten_head = "手書きの前文（保持対象）"
            handwritten_tail = "手書きの後文（保持対象）"
            text = dashboard.read_text(encoding="utf-8")
            text = text.replace("## 区分サマリ", f"{handwritten_head}\n\n## 区分サマリ")
            dashboard.write_text(
                f"{text}\n{handwritten_tail}\n", encoding="utf-8", newline="\n"
            )

            def read(rel: str) -> str:
                return (pr.repo_root / rel).read_text(encoding="utf-8")

            self.assertEqual(indexes.rebuild_indexes(pr), _SHARED_INDEXES)
            self.assertIn(indexes.PR_ONLY_DASHBOARD_SUMMARY, read(_SHARED_INDEXES[0]))
            self.assertIn(indexes.PR_ONLY_DASHBOARD_ACTIVE_TICKETS, read(_SHARED_INDEXES[0]))
            for rel in _SHARED_INDEXES[1:]:
                self.assertIn(indexes.PR_ONLY_SECTION_LIST, read(rel))
            self.assertNotIn("## 進行中（active）", read("management/04.tickets/index.md"))
            self.assertIn(handwritten_head, read(_SHARED_INDEXES[0]))
            self.assertIn(handwritten_tail, read(_SHARED_INDEXES[0]))
            fixed = {rel: read(rel) for rel in _SHARED_INDEXES}
            self.assertEqual(indexes.rebuild_indexes(pr), [])

            records = self._populate(mgmt)
            review_paths = sorted(
                (p.parent / "review" / "index.md").relative_to(pr.repo_root).as_posix()
                for p in records.values()
            )
            self.assertEqual(sorted(indexes.rebuild_indexes(pr)), review_paths)
            for key, path in records.items():
                review = (path.parent / "review" / "index.md").read_text(encoding="utf-8")
                self.assertIn(f"[finding-{key}](findings/finding-{key}.md)", review)
            self.assertEqual({rel: read(rel) for rel in _SHARED_INDEXES}, fixed)
            self.assertEqual(indexes.rebuild_indexes(pr), [])

            self.assertEqual(indexes.rebuild_indexes(local), _SHARED_INDEXES)
            tickets = read("management/04.tickets/index.md")
            for expected in ("## 進行中（active）", "## 完了・中止（closed）", _tkt(1), _tkt(2)):
                self.assertIn(expected, tickets)
            for rel in _SHARED_INDEXES:
                self.assertNotIn("pr-only", read(rel))
            self.assertIn(_disc(1), read("management/02.discussions/index.md"))
            self.assertIn(_adr(1), read("management/03.adr/index.md"))
            self.assertIn("deploy", read("management/05.runbooks/index.md"))
            self.assertIn(_tkt(1), read("management/index.md"))
            self.assertIn(handwritten_head, read("management/index.md"))
            self.assertIn(handwritten_tail, read("management/index.md"))

    def test_check_index_freshness_under_pr_only(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ctx = self._install_indexes(Path(td), integration_policy="pr-only")
            records = self._populate(ctx.management_root)
            review = {
                key: (path.parent / "review" / "index.md").relative_to(ctx.repo_root).as_posix()
                for key, path in records.items()
            }

            def check(mode: str, target: str | None, context=ctx, **kwargs) -> list[str]:
                return indexes.check_index_freshness(
                    context, current_branch=None, mode=mode, target_branch=target, **kwargs
                )

            table = (
                ("integration", None, ["a", "b", "rb"]),
                ("integration", "feature/a", ["a", "b", "rb"]),
                ("pr", "feature/a", ["a"]),
                ("pr", "feature/b", ["b"]),
                ("pr", "chore/admin", []),
                ("pr", None, []),
            )
            before = snapshot_tree(ctx.repo_root)
            for mode, target, keys in table:
                for kwargs in ({}, {"integration_policy": "pr-only"}):
                    with self.subTest(mode=mode, target=target, explicit=bool(kwargs)):
                        stale = check(mode, target, **kwargs)
                        self.assertEqual(
                            sorted(stale), sorted(_SHARED_INDEXES + [review[k] for k in keys])
                        )
                        if mode == "pr":  # shared files come first, in definition order
                            self.assertEqual(stale[:5], _SHARED_INDEXES)
            self.assertEqual(snapshot_tree(ctx.repo_root), before)

            # explicit argument overrides the manifest; omission resolves it
            self.assertEqual(check("pr", None, integration_policy="local-update"), [])
            local = dataclasses.replace(ctx, manifest={"integration_branch": "develop"})
            self.assertEqual(check("pr", None, context=local), [])
            self.assertEqual(
                check("pr", None, context=local, integration_policy="pr-only"), _SHARED_INDEXES
            )
            for value in ("invalid", "", "PR-ONLY"):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    check("pr", None, integration_policy=value)
            broken = dataclasses.replace(ctx, manifest={"integration_policy": "unknown"})
            with self.assertRaises(AicoError):
                check("pr", None, context=broken)

            # once the notices are in place, only a later manual edit is reported
            for scope in ("dashboard", "discussions", "adr", "tickets", "runbooks"):
                indexes.rebuild_indexes(ctx, scope=scope)
            self.assertEqual(check("pr", None), [])
            for rel in _SHARED_INDEXES:
                with self.subTest(edited=rel):
                    path = ctx.repo_root / rel
                    original = path.read_bytes()
                    path.write_bytes(original.replace("PR 型運用".encode(), "手動編集".encode(), 1))
                    self.assertEqual(check("pr", None), [rel])
                    path.write_bytes(original)

    def test_check_ticket_reflected_in_indexes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pr = self._install_indexes(Path(td), integration_policy="pr-only")
            local = dataclasses.replace(pr, manifest={"integration_branch": "develop"})
            _write_record(
                pr.management_root,
                "ticket",
                _tkt(1),
                status="done",
                phase="closing",
                phase_status="done",
            )
            ticket = validation.collect_records(pr.management_root)[0]
            before = snapshot_tree(pr.repo_root)
            self.assertTrue(indexes.check_ticket_reflected_in_indexes(pr, ticket))
            self.assertFalse(indexes.check_ticket_reflected_in_indexes(local, ticket))
            self.assertEqual(snapshot_tree(pr.repo_root), before)

            indexes.rebuild_indexes(local)
            self.assertTrue(indexes.check_ticket_reflected_in_indexes(local, ticket))
            self.assertTrue(indexes.check_ticket_reflected_in_indexes(pr, ticket))


if __name__ == "__main__":
    unittest.main()
