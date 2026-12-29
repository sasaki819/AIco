"""Lightweight standard-library YAML frontmatter parser and serializer.

Supports AIco's flat schema: strings, null, and list[str].
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .cli import AicoError
from .fs import UnreadableFileError, read_text_utf8

NO_FRONTMATTER = "YAML frontmatter がありません"
KEY_VALUE_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(.*)$")
YAML_RESERVED = {
    "null",
    "Null",
    "NULL",
    "~",
    "true",
    "True",
    "TRUE",
    "false",
    "False",
    "FALSE",
    "yes",
    "Yes",
    "YES",
    "no",
    "No",
    "NO",
}


def _unquote_scalar(raw: str) -> Any:
    s = raw.strip()
    if s == "":
        return ""
    if s in ("null", "Null", "NULL", "~"):
        return None
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        try:
            return json.loads(s)
        except json.JSONDecodeError as exc:
            raise AicoError(f"YAML 二重引用符文字列の構文が不正です: {raw!r}") from exc
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        return s[1:-1].replace("''", "'")
    return s


def _parse_inline_list(raw: str) -> list[str]:
    inner = raw.strip()[1:-1].strip()
    if not inner:
        return []
    items: list[str] = []
    buf: list[str] = []
    in_quote: str | None = None
    escape = False
    for ch in inner:
        if escape:
            buf.append(ch)
            escape = False
            continue
        if in_quote == '"' and ch == "\\":
            buf.append(ch)
            escape = True
            continue
        if in_quote is not None:
            buf.append(ch)
            if ch == in_quote:
                in_quote = None
            continue
        if ch in ('"', "'"):
            in_quote = ch
            buf.append(ch)
            continue
        if ch == ",":
            token = "".join(buf).strip()
            val = _unquote_scalar(token)
            if val is None or not isinstance(val, str):
                raise AicoError(f"frontmatter 配列要素は文字列である必要があります: {token!r}")
            items.append(val)
            buf = []
            continue
        buf.append(ch)
    if in_quote is not None:
        raise AicoError(f"frontmatter 配列の引用符が閉じられていません: {raw!r}")
    token = "".join(buf).strip()
    if token:
        val = _unquote_scalar(token)
        if val is None or not isinstance(val, str):
            raise AicoError(f"frontmatter 配列要素は文字列である必要があります: {token!r}")
        items.append(val)
    return items


def has_frontmatter(text: str) -> bool:
    lines = text.splitlines()
    return bool(lines and lines[0].strip() == "---")


@dataclass(frozen=True)
class _Entry:
    """One key with its value, written in lines[start:end]."""

    value: Any
    start: int
    end: int


def _normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _split_lines(norm: str) -> tuple[list[str], int] | None:
    """Return (all lines, index of the closing '---'), or None if the text has no frontmatter."""
    if not norm.startswith("---\n") and norm != "---":
        return None
    lines = norm.split("\n")
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines, i
    raise AicoError("YAML frontmatter の閉じ '---' が見つかりません")


def _scan_entries(lines: list[str], end_idx: int) -> dict[str, _Entry]:
    """Parse the lines between the opening '---' (line 0) and the closing one (end_idx)."""
    entries: dict[str, _Entry] = {}
    i = 1
    while i < end_idx:
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if line[0].isspace():
            raise AicoError(f"YAML frontmatter に不正なインデントがあります: {line!r}")
        m = KEY_VALUE_RE.match(line)
        if not m:
            raise AicoError(f"YAML frontmatter の行書式が不正です: {line!r}")
        key = m.group(1)
        val_raw = m.group(2).strip()
        if key in entries:
            raise AicoError(f"YAML frontmatter に重複キーがあります: {key}")

        value: Any
        entry_end = i + 1
        if val_raw == "":
            items: list[str] = []
            for j in range(i + 1, end_idx):
                sub = lines[j]
                stripped = sub.lstrip()
                if not stripped or stripped.startswith("#"):
                    continue
                if stripped.startswith("- ") or stripped == "-":
                    item_raw = stripped[2:].strip() if stripped.startswith("- ") else ""
                    val = _unquote_scalar(item_raw)
                    if val is None or not isinstance(val, str):
                        raise AicoError(
                            f"YAML frontmatter の配列要素は文字列である必要があります: {sub!r}"
                        )
                    items.append(val)
                    entry_end = j + 1
                elif sub[0].isspace():
                    raise AicoError(
                        f"YAML frontmatter のネスト構造は未対応です: {sub!r}"
                    )
                else:
                    break
            value = items or ""
        elif val_raw.startswith("[") and val_raw.endswith("]"):
            value = _parse_inline_list(val_raw)
        else:
            value = _unquote_scalar(val_raw)
        entries[key] = _Entry(value, i, entry_end)
        i = entry_end
    return entries


def parse_frontmatter(text: str) -> tuple[dict[str, Any] | None, str]:
    """Parse YAML frontmatter and return (data_or_None, body_text)."""
    norm = _normalize_newlines(text)
    split = _split_lines(norm)
    if split is None:
        return None, norm
    lines, end_idx = split
    data = {key: entry.value for key, entry in _scan_entries(lines, end_idx).items()}
    return data, "\n".join(lines[end_idx + 1 :])


def read_frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    """Read a file that must have frontmatter. Every failure is an UnreadableFileError."""
    text = read_text_utf8(path, reject_bom=True)
    try:
        data, body = parse_frontmatter(text)
    except AicoError as exc:
        raise UnreadableFileError(path, str(exc)) from exc
    if data is None:
        raise UnreadableFileError(path, NO_FRONTMATTER)
    return data, body


def format_yaml_scalar(value: Any) -> str:
    """Format a scalar value deterministically for YAML frontmatter."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    s = str(value)
    if s == "":
        return '""'
    needs_quote = (
        s in YAML_RESERVED
        or s[0] in ("-", "?", ":", "[", "]", "{", "}", "#", "&", "*", "!", "|", ">", "'", '"', "%", "@", "`", " ")
        or s[-1] == " "
        or ": " in s
        or " #" in s
        or "\n" in s
        or "\t" in s
        or '"' in s
    )
    if needs_quote:
        return json.dumps(s, ensure_ascii=False)
    return s


def format_yaml_list(items: list[str]) -> str:
    """Format a list[str] inline (for templates)."""
    if not items:
        return "[]"
    return "[" + ", ".join(format_yaml_scalar(x) for x in items) + "]"


def _format_entry(key: str, value: Any) -> list[str]:
    if not isinstance(value, list):
        return [f"{key}: {format_yaml_scalar(value)}"]
    if not value:
        return [f"{key}: []"]
    return [f"{key}:", *(f"  - {format_yaml_scalar(item)}" for item in value)]


def dump_frontmatter(data: dict[str, Any], body: str, key_order: list[str] | None = None) -> str:
    """Serialize frontmatter dict + body into UTF-8 LF Markdown."""
    keys: list[str] = []
    if key_order:
        for k in key_order:
            if k in data:
                keys.append(k)
    for k in data:
        if k not in keys:
            keys.append(k)

    out_lines = ["---"]
    for k in keys:
        out_lines.extend(_format_entry(k, data[k]))
    out_lines.append("---")

    result = "\n".join(out_lines) + "\n" + _normalize_newlines(body)
    if not result.endswith("\n"):
        result += "\n"
    return result


def rewrite_frontmatter(text: str, new_data: dict[str, Any], key_order: list[str] | None = None) -> str:
    """Return text with its frontmatter values replaced by new_data, in LF.

    Only the lines of changed keys are rewritten; every other line, including the body, stays as is.
    A new key goes before the next key of key_order (above the comments of that key), or at the end.
    A key missing from new_data is removed.
    """
    split = _split_lines(_normalize_newlines(text))
    if split is None:
        raise AicoError(NO_FRONTMATTER)
    lines, end_idx = split
    entries = _scan_entries(lines, end_idx)

    replaced: dict[int, tuple[int, list[str]]] = {}  # first line -> (end of the old lines, new lines)
    for key, entry in entries.items():
        if key not in new_data:
            replaced[entry.start] = (entry.end, [])
        elif new_data[key] != entry.value:
            replaced[entry.start] = (entry.end, _format_entry(key, new_data[key]))

    order = list(key_order or [])
    inserted: dict[int, list[str]] = {}  # line -> new lines to put before it
    for key in [*order, *(k for k in new_data if k not in order)]:
        if key not in new_data or key in entries:
            continue
        following = order[order.index(key) + 1 :] if key in order else []
        pos = next((entries[k].start for k in following if k in entries), end_idx)
        while pos < end_idx and lines[pos - 1].lstrip().startswith("#"):
            pos -= 1
        inserted.setdefault(pos, []).extend(_format_entry(key, new_data[key]))

    out_lines: list[str] = []
    i = 0
    while i < len(lines):
        out_lines.extend(inserted.get(i, ()))
        old_end, new_lines = replaced.get(i, (i + 1, [lines[i]]))
        out_lines.extend(new_lines)
        i = old_end
    return "\n".join(out_lines)
