"""Cross-reference resolution (forward + backlinks) and bulk bidirectional completion.

Depends on _lib/validation.py one way only; validation.py must not import this module.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .cli import AicoError, to_posix_rel
from .fs import write_text_atomic
from .manifest import AicoContext
from .validation import (
    BIDIRECTIONAL_REFS,
    FOLLOWUP_KINDS,
    SCHEMA_KEYS,
    RecordInfo,
    collect_records,
    rewrite_record,
)

RecordKey = tuple[str, str]
BACKLINK_KEYS: tuple[str, ...] = (
    "parent",
    "children",
    "discussions",
    "adrs",
    "tickets",
    "supersedes",
    "followup_from",
)

# (src_kind, src_key, dst_kinds, key derived on the referenced record)
_BACKLINK_EDGES: tuple[tuple[str, str, tuple[str, ...], str], ...] = (
    *(
        (src_kind, src_key, (dst_kind,), dst_key)
        for (src_kind, src_key), (dst_kind, dst_key, _mode) in BIDIRECTIONAL_REFS.items()
    ),
    ("adr", "superseded_by", ("adr",), "supersedes"),
    ("runbook_record", "followups", FOLLOWUP_KINDS, "followup_from"),
)

# Kinds that take part in bidirectional references, with labels for error messages
_KIND_LABELS = {"discussion": "議事録", "adr": " ADR ", "ticket": "チケット"}


@dataclass(frozen=True)
class ResolvedRelations:
    """Relations of one record: IDs written in its frontmatter plus IDs derived from other records."""

    kind: str
    record_id: str
    canonical_id: str
    archived: bool
    parent: str | None
    children: tuple[str, ...]
    discussions: tuple[str, ...]
    adrs: tuple[str, ...]
    tickets: tuple[str, ...]
    superseded_by: str | None
    supersedes: tuple[str, ...]
    followups: tuple[str, ...]
    followup_from: tuple[str, ...]
    backlinks: dict[str, tuple[str, ...]]  # derived only (absent from the record's own frontmatter)


def canonical_record_key(rec: RecordInfo) -> RecordKey:
    """Return the unique (kind, id) key. Runbook records are qualified as <runbook>/<record-id>."""
    if rec.kind == "runbook_record":
        return (rec.kind, f"{rec.runbook_slug}/{rec.record_id}")
    return (rec.kind, rec.record_id)


def _own_ids(rec: RecordInfo, key: str) -> set[str]:
    """Return IDs written under a reference key, ignoring keys and values the schema does not allow."""
    schema = SCHEMA_KEYS.get(rec.kind, {})
    raw = rec.data.get(key)
    if key in schema.get("nullable", ()):
        values: list[Any] = [raw]
    elif key in schema.get("lists", ()) and isinstance(raw, list):
        values = raw
    else:
        values = []
    return {v for v in values if isinstance(v, str) and v.strip()}


def build_relations_index(records: Iterable[RecordInfo]) -> dict[RecordKey, ResolvedRelations]:
    """Resolve forward and derived references of the given records, tolerating broken ones.

    IDs written in a record are kept even if the target is not among `records` (it may be broken,
    or just archived and excluded); such an ID only yields no backlink. Reporting broken
    references is up to doctor.py.
    """
    by_key: dict[RecordKey, RecordInfo] = {canonical_record_key(rec): rec for rec in records}

    derived: dict[RecordKey, dict[str, set[str]]] = {key: {} for key in by_key}
    for (kind, canonical_id), rec in by_key.items():
        for src_kind, src_key, dst_kinds, dst_key in _BACKLINK_EDGES:
            if kind != src_kind:
                continue
            for target_id in _own_ids(rec, src_key):
                for dst_kind in dst_kinds:
                    if (dst_kind, target_id) in derived:
                        derived[(dst_kind, target_id)].setdefault(dst_key, set()).add(canonical_id)

    index: dict[RecordKey, ResolvedRelations] = {}
    for (kind, canonical_id), rec in by_key.items():
        merged: dict[str, tuple[str, ...]] = {}
        backlinks: dict[str, tuple[str, ...]] = {}
        for name in BACKLINK_KEYS:
            own = _own_ids(rec, name)
            found = derived[(kind, canonical_id)].get(name, set())
            merged[name] = tuple(sorted(own | found))
            if found - own:
                backlinks[name] = tuple(sorted(found - own))
        own_parent = next(iter(_own_ids(rec, "parent")), None)
        index[(kind, canonical_id)] = ResolvedRelations(
            kind=kind,
            record_id=rec.record_id,
            canonical_id=canonical_id,
            archived=rec.archived,
            parent=own_parent or next(iter(merged["parent"]), None),
            children=merged["children"],
            discussions=merged["discussions"],
            adrs=merged["adrs"],
            tickets=merged["tickets"],
            superseded_by=next(iter(_own_ids(rec, "superseded_by")), None),
            supersedes=merged["supersedes"],
            followups=tuple(sorted(_own_ids(rec, "followups"))),
            followup_from=merged["followup_from"],
            backlinks=backlinks,
        )
    return index


def load_relations_index(
    management_root: Path,
    *,
    include_archived: bool = True,
) -> dict[RecordKey, ResolvedRelations]:
    """Collect all primary records under management_root and resolve their relations."""
    return build_relations_index(collect_records(management_root, include_archived=include_archived))


def get_record_relations(
    relations_index: Mapping[RecordKey, ResolvedRelations],
    kind: str,
    canonical_id: str,
) -> ResolvedRelations | None:
    """Look up one record. For runbook_record, canonical_id must be '<runbook>/<record-id>'."""
    return relations_index.get((kind, canonical_id))


def _written_refs(rec: RecordInfo, key: str) -> tuple[list[Any], str | None]:
    """Return (values written under key, error). Unlike _own_ids(), malformed values are not hidden."""
    raw = rec.data.get(key)
    if raw is None or raw == "":
        return [], None
    if key in SCHEMA_KEYS[rec.kind]["lists"]:
        if isinstance(raw, list):
            return raw, None
        return [], f"{key} が文字列配列ではありません: {raw!r}"
    if isinstance(raw, str):
        return [raw], None
    return [], f"{key} が文字列ではありません: {raw!r}"


def _find_ref_errors(ctx: AicoContext, by_key: Mapping[RecordKey, RecordInfo]) -> list[str]:
    """List every reference problem that makes bidirectional completion ambiguous or unsafe."""
    errors: list[str] = []
    listed_by: dict[str, set[str]] = {}  # child ticket ID -> tickets whose children contain it
    own_parent: dict[str, str] = {}
    for (kind, rec_id), rec in by_key.items():
        rel = to_posix_rel(rec.path, ctx.repo_root)
        for (src_kind, key), (dst_kind, _dst_key, _mode) in BIDIRECTIONAL_REFS.items():
            if kind != src_kind:
                continue
            values, malformed = _written_refs(rec, key)
            if malformed is not None:
                errors.append(f"{rel}: {malformed}")
            for target_id in values:
                if dst_kind == kind and target_id == rec_id:
                    errors.append(f"{rel}: {key} が自分自身を参照しています: {target_id}")
                elif (dst_kind, target_id) not in by_key:
                    errors.append(
                        f"{rel}: {key} '{target_id}' が実在する{_KIND_LABELS[dst_kind]}ではありません"
                    )
                elif key == "children":
                    listed_by.setdefault(target_id, set()).add(rec_id)
                elif key == "parent":
                    own_parent[rec_id] = target_id

    for child_id, listed in sorted(listed_by.items()):
        parent_id = own_parent.get(child_id)
        if len(listed | ({parent_id} if parent_id else set())) > 1:
            rel = to_posix_rel(by_key[("ticket", child_id)].path, ctx.repo_root)
            errors.append(
                f"{rel}: 親チケットが競合しています"
                f"（自身の parent: {parent_id or 'なし'}、children に含む親: {', '.join(sorted(listed))}）"
            )
    return errors


def sync_all_bidirectional_refs(
    ctx: AicoContext,
    *,
    timestamp: str,
    dry_run: bool = False,
) -> list[str]:
    """Complete one-sided references of all records (archived included) on their counterparts.

    Any broken, self, or conflicting-parent reference aborts before the first write, with all
    problems listed. `updated` of a ticket is kept, as in sync_bidirectional_ref(). Returns sorted
    repo-relative POSIX paths of changed (or, with dry_run, to be changed) files. Rerunning
    without new one-sided references changes nothing.
    """
    by_key: dict[RecordKey, RecordInfo] = {
        canonical_record_key(rec): rec
        for rec in collect_records(ctx.management_root, include_archived=True)
        if rec.kind in _KIND_LABELS
    }
    errors = _find_ref_errors(ctx, by_key)
    if errors:
        raise AicoError(
            "参照に不整合があるため、双方向参照の補完を中止しました（記録は変更していません）:\n- "
            + "\n- ".join(errors)
        )

    missing: dict[RecordKey, dict[str, set[str]]] = {}
    for (kind, rec_id), rec in by_key.items():
        for (src_kind, key), (dst_kind, dst_key, _mode) in BIDIRECTIONAL_REFS.items():
            if kind != src_kind:
                continue
            for target_id in _written_refs(rec, key)[0]:
                if rec_id not in _written_refs(by_key[(dst_kind, target_id)], dst_key)[0]:
                    missing.setdefault((dst_kind, target_id), {}).setdefault(dst_key, set()).add(rec_id)

    pending: list[tuple[Path, str]] = []
    for (kind, rec_id), additions in missing.items():
        rec = by_key[(kind, rec_id)]
        new_data = dict(rec.data)
        if kind != "ticket":
            new_data["updated"] = timestamp
        for key, ids in additions.items():
            if key in SCHEMA_KEYS[kind]["lists"]:
                new_data[key] = [*_written_refs(rec, key)[0], *sorted(ids)]
            else:
                (new_data[key],) = ids
        pending.append((rec.path, rewrite_record(rec, new_data)))

    changed: list[str] = []
    for path, content in pending:
        if write_text_atomic(path, content, dry_run=dry_run):
            changed.append(to_posix_rel(path, ctx.repo_root))
    return sorted(changed)
