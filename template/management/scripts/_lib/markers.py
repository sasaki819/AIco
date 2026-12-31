"""Marker parsing, validation, and safe block replacement.

Supports:
- <!-- AICO:BEGIN --> ... <!-- AICO:END -->
- <!-- AICO:AUTO:BEGIN:<id> --> ... <!-- AICO:AUTO:END:<id> -->
- <!-- AICO:OVERRIDE:BEGIN --> ... <!-- AICO:OVERRIDE:END -->
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .cli import AicoError
from .naming import is_valid_slug

MANAGED_BEGIN_RE = re.compile(r"^[ \t]*<!-- AICO:BEGIN -->[ \t]*$")
MANAGED_END_RE = re.compile(r"^[ \t]*<!-- AICO:END -->[ \t]*$")
AUTO_BEGIN_RE = re.compile(r"^[ \t]*<!-- AICO:AUTO:BEGIN:([^>\s]+) -->[ \t]*$")
AUTO_END_RE = re.compile(r"^[ \t]*<!-- AICO:AUTO:END:([^>\s]+) -->[ \t]*$")
OVERRIDE_BEGIN_RE = re.compile(r"^[ \t]*<!-- AICO:OVERRIDE:BEGIN -->[ \t]*$")
OVERRIDE_END_RE = re.compile(r"^[ \t]*<!-- AICO:OVERRIDE:END -->[ \t]*$")
FORBIDDEN_AICO_MARKER_LINE_RE = re.compile(r"^[ \t]*<!-- AICO:")
HASH_MANAGED_BEGIN_RE = re.compile(r"^[ \t]*# AICO:BEGIN[ \t]*$")
HASH_MANAGED_END_RE = re.compile(r"^[ \t]*# AICO:END[ \t]*$")

OVERRIDE_BEGIN_LINE = "<!-- AICO:OVERRIDE:BEGIN -->"
OVERRIDE_END_LINE = "<!-- AICO:OVERRIDE:END -->"
MANAGED_BEGIN_LINE = "<!-- AICO:BEGIN -->"
MANAGED_END_LINE = "<!-- AICO:END -->"
_STRICT_EOL_RE = re.compile(r"\r\n|\n|\r")


def split_lines_strict(text: str) -> list[tuple[str, str]]:
    """Split text into (line_body, eol) pairs strictly on CRLF, LF, or CR."""
    if not text:
        return []
    lines: list[tuple[str, str]] = []
    pos = 0
    for m in _STRICT_EOL_RE.finditer(text):
        lines.append((text[pos : m.start()], m.group(0)))
        pos = m.end()
    if pos < len(text):
        lines.append((text[pos:], ""))
    return lines


def detect_insert_eol(outside_text: str) -> str:
    """Return '\\r\\n' iff outside_text uses CRLF exclusively, else '\\n'."""
    eols = {eol for _, eol in split_lines_strict(outside_text) if eol}
    return "\r\n" if eols == {"\r\n"} else "\n"


def is_text_blank_strict(text: str) -> bool:
    """Return True if text has no non-whitespace characters across strictly split lines."""
    return all(body.strip() == "" for body, _ in split_lines_strict(text))


@dataclass(frozen=True)
class MarkerBlock:
    kind: str  # "managed", "auto", or "override"
    label: str | None  # None for managed/override, <id> for auto
    begin_line: int  # 0-based line index of begin marker
    end_line: int  # 0-based line index of end marker


def _format_begin_tag(kind: str, label: str | None) -> str:
    if kind == "managed":
        return "AICO:BEGIN"
    if kind == "override":
        return "AICO:OVERRIDE:BEGIN"
    return f"AICO:AUTO:BEGIN:{label}"


def validate_markers(
    text: str,
    *,
    check_override_trailing: bool = True,
) -> tuple[list[MarkerBlock], list[str]]:
    """Parse and validate all AIco markers in text."""
    lines = [body for body, _ in split_lines_strict(text)]
    blocks: list[MarkerBlock] = []
    errors: list[str] = []

    open_block: tuple[str, str | None, int] | None = None
    seen_managed = False
    seen_override = False
    seen_auto_labels: set[str] = set()

    for idx, line in enumerate(lines):
        lineno = idx + 1
        if MANAGED_BEGIN_RE.match(line):
            if open_block is not None:
                errors.append(
                    f"L{lineno}: マーカーが入れ子になっています（AICO:BEGIN）"
                )
            elif seen_managed:
                errors.append(f"L{lineno}: AICO:BEGIN ブロックが重複しています")
                open_block = ("managed", None, idx)
            else:
                seen_managed = True
                open_block = ("managed", None, idx)
            continue

        if MANAGED_END_RE.match(line):
            if open_block is None:
                errors.append(
                    f"L{lineno}: 対応する AICO:BEGIN がない AICO:END を検出しました"
                )
            elif open_block[0] != "managed":
                tag = _format_begin_tag(open_block[0], open_block[1])
                errors.append(
                    f"L{lineno}: {tag} に対して AICO:END が閉じられています"
                )
                open_block = None
            else:
                blocks.append(MarkerBlock("managed", None, open_block[2], idx))
                open_block = None
            continue

        if OVERRIDE_BEGIN_RE.match(line):
            if open_block is not None:
                errors.append(
                    f"L{lineno}: マーカーが入れ子になっています（AICO:OVERRIDE:BEGIN）"
                )
            elif seen_override:
                errors.append(f"L{lineno}: AICO:OVERRIDE:BEGIN ブロックが重複しています")
                open_block = ("override", None, idx)
            else:
                seen_override = True
                open_block = ("override", None, idx)
            continue

        if OVERRIDE_END_RE.match(line):
            if open_block is None:
                errors.append(
                    f"L{lineno}: 対応する AICO:OVERRIDE:BEGIN がない AICO:OVERRIDE:END を検出しました"
                )
            elif open_block[0] != "override":
                tag = _format_begin_tag(open_block[0], open_block[1])
                errors.append(
                    f"L{lineno}: {tag} に対して AICO:OVERRIDE:END が閉じられています"
                )
                open_block = None
            else:
                blocks.append(MarkerBlock("override", None, open_block[2], idx))
                open_block = None
            continue

        m_begin = AUTO_BEGIN_RE.match(line)
        if m_begin:
            label = m_begin.group(1)
            if not is_valid_slug(label):
                errors.append(
                    f"L{lineno}: AICO:AUTO マーカーの <id> 書式が不正です: {label!r}"
                )
            if open_block is not None:
                errors.append(
                    f"L{lineno}: マーカーが入れ子になっています（AICO:AUTO:BEGIN:{label}）"
                )
            elif label in seen_auto_labels:
                errors.append(
                    f"L{lineno}: 同一 <id> の AICO:AUTO ブロックが重複しています: {label}"
                )
                open_block = ("auto", label, idx)
            else:
                seen_auto_labels.add(label)
                open_block = ("auto", label, idx)
            continue

        m_end = AUTO_END_RE.match(line)
        if m_end:
            label = m_end.group(1)
            if open_block is None:
                errors.append(
                    f"L{lineno}: 対応する開始マーカーがない AICO:AUTO:END:{label} を検出しました"
                )
            elif open_block[0] != "auto":
                tag = _format_begin_tag(open_block[0], open_block[1])
                errors.append(
                    f"L{lineno}: {tag} に対して AICO:AUTO:END:{label} が閉じられています"
                )
                open_block = None
            elif open_block[1] != label:
                errors.append(
                    f"L{lineno}: マーカー <id> が不一致です（開始: {open_block[1]}, 終了: {label}）"
                )
                open_block = None
            else:
                blocks.append(MarkerBlock("auto", label, open_block[2], idx))
                open_block = None
            continue

    if open_block is not None:
        kind, label, start_idx = open_block
        tag = _format_begin_tag(kind, label)
        errors.append(
            f"L{start_idx + 1}: {tag} に対応する終了マーカーが欠落しています"
        )

    if check_override_trailing:
        override_blocks = [b for b in blocks if b.kind == "override"]
        if override_blocks:
            last_override = override_blocks[-1]
            for trail_idx in range(last_override.end_line + 1, len(lines)):
                if lines[trail_idx].strip() != "":
                    errors.append(
                        f"L{trail_idx + 1}: AICO:OVERRIDE:END の後ろに空行以外のテキストが存在します"
                    )
                    break

    return blocks, errors


def find_forbidden_marker_lines(text: str) -> list[int]:
    """Return 1-based line numbers containing a line-leading '<!-- AICO:' marker (fence-agnostic)."""
    result: list[int] = []
    for idx, (line, _) in enumerate(split_lines_strict(text)):
        if FORBIDDEN_AICO_MARKER_LINE_RE.match(line):
            result.append(idx + 1)
    return result


def trim_override_body(override_body: str) -> str:
    """Remove leading/trailing empty or whitespace-only lines while preserving
    within-line leading indentation and trailing spaces (e.g. Markdown hard line breaks).
    """
    norm = override_body.replace("\r\n", "\n").replace("\r", "\n")
    lines = norm.split("\n")
    start = 0
    end = len(lines)
    while start < end and lines[start].strip() == "":
        start += 1
    while end > start and lines[end - 1].strip() == "":
        end -= 1
    return "\n".join(lines[start:end])


def remove_override_block(text: str) -> str:
    """Cleanly remove <!-- AICO:OVERRIDE:BEGIN --> ... <!-- AICO:OVERRIDE:END --> and its preceding separator blank line."""
    blocks, errors = validate_markers(text)
    if errors:
        raise AicoError("マーカー不整合のためオーバーレイ除去を中止しました: " + "; ".join(errors))

    override_block = next((b for b in blocks if b.kind == "override"), None)
    if override_block is None:
        return text

    lines = [body for body, _ in split_lines_strict(text)]
    before_lines = list(lines[: override_block.begin_line])
    while before_lines and before_lines[-1] == "":
        before_lines.pop()
    if not before_lines:
        return ""
    return "\n".join(before_lines) + "\n"


def upsert_override_block(text: str, override_body: str) -> str:
    """Inject or replace the trailing AICO:OVERRIDE block (or cleanly remove it if override_body is empty/whitespace-only)."""
    base = remove_override_block(text)
    forbidden = find_forbidden_marker_lines(override_body)
    if forbidden:
        line_refs = ", ".join(f"L{n}" for n in forbidden)
        raise AicoError(f"オーバーレイ本文に禁止マーカー行（<!-- AICO:）が含まれています ({line_refs})")

    trimmed = trim_override_body(override_body)
    if not trimmed:
        return base

    base_lines = base.replace("\r\n", "\n").replace("\r", "\n").splitlines()
    while base_lines and base_lines[-1] == "":
        base_lines.pop()

    block = f"{OVERRIDE_BEGIN_LINE}\n\n{trimmed}\n\n{OVERRIDE_END_LINE}\n"
    if not base_lines:
        return block
    return "\n".join(base_lines) + "\n\n" + block


def _replace_block(
    text: str,
    *,
    kind: str,
    label: str | None,
    new_inner: str,
) -> str:
    blocks, errors = validate_markers(text)
    if errors:
        raise AicoError("マーカー不整合のため更新を中止しました: " + "; ".join(errors))

    target: MarkerBlock | None = None
    for b in blocks:
        if b.kind == kind and b.label == label:
            target = b
            break

    if target is None:
        tag = _format_begin_tag(kind, label)
        raise AicoError(f"対象マーカーが見つかりません: {tag}")

    strict_lines = split_lines_strict(text)
    before = "".join(b + e for b, e in strict_lines[: target.begin_line + 1])
    if before and not before.endswith(("\n", "\r")):
        before += "\n"
    after = "".join(b + e for b, e in strict_lines[target.end_line :])
    inner = new_inner.replace("\r\n", "\n").replace("\r", "\n")
    if kind == "auto":
        stripped = inner.strip("\n")
        inner = f"\n{stripped}\n\n" if stripped else "\n"
    elif inner and not inner.endswith("\n"):
        inner += "\n"
    return before + inner + after


def _render_managed_block_lines(new_inner: str) -> list[str]:
    inner_lines = [body for body, _ in split_lines_strict(new_inner)]
    return [MANAGED_BEGIN_LINE, *inner_lines, MANAGED_END_LINE]


def append_managed_block_preserve_eol(text: str, new_inner: str) -> str:
    """Append <!-- AICO:BEGIN --> ... <!-- AICO:END --> at EOF while preserving existing line endings."""
    insert_eol = detect_insert_eol(text)
    block = insert_eol.join(_render_managed_block_lines(new_inner)) + insert_eol
    strict_lines = split_lines_strict(text)
    if all(body.strip() == "" for body, _ in strict_lines):
        return block
    last_body, last_eol = strict_lines[-1]
    if last_eol == "":
        return text + insert_eol + insert_eol + block
    if last_body == "":
        return text + block
    sep_eol = "\r" if last_eol == "\r" and insert_eol == "\n" else insert_eol
    return text + sep_eol + block


def replace_managed_block_preserve_eol(
    text: str,
    new_inner: str,
    *,
    check_override_trailing: bool = False,
) -> str:
    """Replace <!-- AICO:BEGIN --> ... <!-- AICO:END --> while preserving outside text and EOLs."""
    blocks, errors = validate_markers(text, check_override_trailing=check_override_trailing)
    if errors:
        raise AicoError("マーカー不整合のため更新を中止しました: " + "; ".join(errors))
    target = next((b for b in blocks if b.kind == "managed"), None)
    if target is None:
        raise AicoError("対象マーカーが見つかりません: AICO:BEGIN")
    strict_lines = split_lines_strict(text)
    before_lines = strict_lines[: target.begin_line]
    after_lines = strict_lines[target.end_line + 1 :]
    before = "".join(b + e for b, e in before_lines)
    after = "".join(b + e for b, e in after_lines)
    outside_has_eol = any(e for _, e in before_lines + after_lines)
    insert_eol = detect_insert_eol(before + after) if outside_has_eol else detect_insert_eol(text)
    end_eol = insert_eol if strict_lines[target.end_line][1] else ""
    block = insert_eol.join(_render_managed_block_lines(new_inner)) + end_eol
    return before + block + after


def remove_managed_block_preserve_eol(
    text: str,
    *,
    check_override_trailing: bool = False,
) -> str | None:
    """Remove <!-- AICO:BEGIN --> ... <!-- AICO:END --> and at most one separator blank line.

    Returns None when only whitespace/blank lines remain outside the managed block.
    """
    blocks, errors = validate_markers(text, check_override_trailing=check_override_trailing)
    if errors:
        raise AicoError("マーカー不整合のため除去を中止しました: " + "; ".join(errors))
    target = next((b for b in blocks if b.kind == "managed"), None)
    if target is None:
        return text
    strict_lines = split_lines_strict(text)
    pre = list(strict_lines[: target.begin_line])
    post = list(strict_lines[target.end_line + 1 :])
    if all(body.strip() == "" for body, _ in pre + post):
        return None
    pre_has_text = any(body.strip() != "" for body, _ in pre)
    post_has_text = any(body.strip() != "" for body, _ in post)
    if pre_has_text and not post_has_text:
        if pre and pre[-1][0] == "":
            pre.pop()
    elif not pre_has_text and post_has_text:
        if post and post[0][0] == "":
            post.pop(0)
    else:
        if pre and pre[-1][0] == "":
            pre.pop()
        elif post and post[0][0] == "":
            post.pop(0)
    return "".join(b + e for b, e in pre + post)


def replace_managed_block(text: str, new_inner: str) -> str:
    """Replace content inside <!-- AICO:BEGIN --> ... <!-- AICO:END -->."""
    return _replace_block(text, kind="managed", label=None, new_inner=new_inner)


def replace_auto_block(text: str, label: str, new_inner: str) -> str:
    """Replace content inside <!-- AICO:AUTO:BEGIN:<label> --> ... <!-- AICO:AUTO:END:<label> -->."""
    return _replace_block(text, kind="auto", label=label, new_inner=new_inner)


def extract_managed_block(text: str) -> str:
    """Extract inner content of <!-- AICO:BEGIN --> ... <!-- AICO:END -->."""
    blocks, errors = validate_markers(text)
    if errors:
        raise AicoError("マーカー不整合: " + "; ".join(errors))
    for b in blocks:
        if b.kind == "managed":
            lines = [body for body, _ in split_lines_strict(text)]
            return "\n".join(lines[b.begin_line + 1 : b.end_line])
    raise AicoError("AICO:BEGIN マーカーが見つかりません")


def validate_hash_managed_markers(text: str) -> tuple[list[MarkerBlock], list[str]]:
    """Parse and validate `# AICO:BEGIN` ... `# AICO:END` markers in line-comment files."""
    lines = [body for body, _ in split_lines_strict(text)]
    blocks: list[MarkerBlock] = []
    errors: list[str] = []
    open_begin: int | None = None
    seen_managed = False

    for idx, line in enumerate(lines):
        lineno = idx + 1
        if HASH_MANAGED_BEGIN_RE.match(line):
            if open_begin is not None:
                errors.append(f"L{lineno}: マーカーが入れ子になっています（# AICO:BEGIN）")
            elif seen_managed:
                errors.append(f"L{lineno}: # AICO:BEGIN ブロックが重複しています")
                open_begin = idx
            else:
                seen_managed = True
                open_begin = idx
        elif HASH_MANAGED_END_RE.match(line):
            if open_begin is None:
                errors.append(f"L{lineno}: 対応する # AICO:BEGIN がない # AICO:END を検出しました")
            else:
                blocks.append(MarkerBlock("managed", None, open_begin, idx))
                open_begin = None

    if open_begin is not None:
        errors.append(f"L{open_begin + 1}: # AICO:BEGIN に対応する終了マーカーが欠落しています")

    return blocks, errors
