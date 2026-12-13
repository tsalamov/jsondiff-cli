"""Structural comparison of JSON documents.

Both documents are flattened into a map of leaf path to scalar value, then
the union of those paths is walked once. This keeps the report readable for
log archive manifests, where the same snapshot is exported twice and only a
few leaves differ.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable


@dataclass(frozen=True)
class Change:
    """One structural difference between two documents."""

    kind: str
    path: str
    left: Any = None
    right: Any = None

    def as_dict(self) -> dict:
        return {
            "kind": self.kind,
            "path": self.path,
            "left": self.left,
            "right": self.right,
        }


def parse_ignore(raw: Iterable[str] | None) -> frozenset[str]:
    """Turn repeated or comma separated --ignore-keys values into a set."""
    keys: set[str] = set()
    for chunk in raw or ():
        for part in str(chunk).split(","):
            part = part.strip()
            if part:
                keys.add(part)
    return frozenset(keys)


def flatten(
    node: Any,
    ignore_keys: frozenset[str] = frozenset(),
    prefix: str = "",
) -> dict[str, Any]:
    """Collapse a document into path to scalar pairs.

    Lists keep their index in the path, so ``entries[2].bytes`` refers to the
    third element of ``entries``. Empty containers contribute no paths.
    """
    if isinstance(node, dict):
        flat: dict[str, Any] = {}
        for key in sorted(node):
            if key in ignore_keys:
                continue
            child = f"{prefix}.{key}" if prefix else str(key)
            flat.update(flatten(node[key], ignore_keys, child))
        return flat
    if isinstance(node, list):
        flat = {}
        for index, item in enumerate(node):
            flat.update(flatten(item, ignore_keys, f"{prefix}[{index}]"))
        return flat
    return {prefix or "$": node}


def diff_documents(
    left: Any,
    right: Any,
    ignore_keys: frozenset[str] = frozenset(),
) -> list[Change]:
    """Return added, removed and changed paths in sorted order."""
    flat_left = flatten(left, ignore_keys)
    flat_right = flatten(right, ignore_keys)
    changes: list[Change] = []
    for path in sorted(set(flat_left) | set(flat_right)):
        if path not in flat_right:
            changes.append(Change("removed", path, left=flat_left[path]))
        elif path not in flat_left:
            changes.append(Change("added", path, right=flat_right[path]))
        elif flat_left[path] != flat_right[path]:
            changes.append(Change("changed", path, flat_left[path], flat_right[path]))
    return changes


def summarise(changes: Iterable[Change]) -> dict[str, int]:
    """Count differences per kind for the JSON report."""
    counts = {"added": 0, "removed": 0, "changed": 0}
    for change in changes:
        counts[change.kind] = counts.get(change.kind, 0) + 1
    return counts


def format_text(changes: Iterable[Change]) -> str:
    """Render differences as one marker line per path."""
    lines = []
    for change in changes:
        if change.kind == "changed":
            lines.append(f"~ {change.path}: {change.left!r} -> {change.right!r}")
        elif change.kind == "added":
            lines.append(f"+ {change.path}: {change.right!r}")
        else:
            lines.append(f"- {change.path}: {change.left!r}")
    return "\n".join(lines)
