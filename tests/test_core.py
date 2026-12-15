"""Unit tests for the flatten, diff and reporting helpers."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from jsondiff.cli import main
from jsondiff.core import (
    Change,
    diff_documents,
    flatten,
    format_text,
    parse_ignore,
    summarise,
)


def kinds(changes):
    return [(change.kind, change.path) for change in changes]


class FlattenTests(unittest.TestCase):
    def test_nested_objects_become_dotted_paths(self):
        flat = flatten({"archive": {"bytes": 10, "name": "a"}})
        self.assertEqual(flat, {"archive.bytes": 10, "archive.name": "a"})

    def test_lists_keep_their_index(self):
        flat = flatten({"entries": [{"id": 1}, {"id": 2}]})
        self.assertEqual(flat["entries[1].id"], 2)

    def test_ignored_keys_are_dropped_at_any_depth(self):
        flat = flatten({"ts": 1, "inner": {"ts": 2, "keep": 3}}, frozenset({"ts"}))
        self.assertEqual(flat, {"inner.keep": 3})

    def test_empty_containers_contribute_nothing(self):
        self.assertEqual(flatten({"a": {}, "b": []}), {})


class DiffTests(unittest.TestCase):
    def test_reports_added_removed_and_changed(self):
        left = {"archive": {"retention_days": 30, "entries": [{"bytes": 1}]}}
        right = {"archive": {"entries": [{"bytes": 2}, {"bytes": 3}]}}
        self.assertEqual(
            kinds(diff_documents(left, right)),
            [
                ("changed", "archive.entries[0].bytes"),
                ("added", "archive.entries[1].bytes"),
                ("removed", "archive.retention_days"),
            ],
        )

    def test_identical_documents_produce_no_changes(self):
        doc = {"archive": {"entries": [1, 2]}}
        self.assertEqual(diff_documents(doc, json.loads(json.dumps(doc))), [])

    def test_ignore_keys_hides_timestamp_noise(self):
        left = {"id": "a", "ts": 1}
        right = {"id": "a", "ts": 9}
        self.assertEqual(diff_documents(left, right, frozenset({"ts"})), [])


class ReportingTests(unittest.TestCase):
    def test_summarise_counts_each_kind(self):
        changes = [Change("added", "a", right=1), Change("removed", "b", left=2)]
        self.assertEqual(summarise(changes), {"added": 1, "removed": 1, "changed": 0})

    def test_text_lines_use_markers(self):
        changes = [Change("changed", "a", 1, 2), Change("added", "b", right=3)]
        self.assertEqual(format_text(changes), "~ a: 1 -> 2\n+ b: 3")

    def test_parse_ignore_accepts_repeated_and_comma_values(self):
        self.assertEqual(
            parse_ignore(["ts, host", "id"]),
            frozenset({"ts", "host", "id"}),
        )


class CliTests(unittest.TestCase):
    def _write(self, directory, name, payload):
        path = Path(directory) / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_exit_code_one_when_documents_differ(self):
        with tempfile.TemporaryDirectory() as tmp:
            left = self._write(tmp, "a.json", {"id": "a"})
            right = self._write(tmp, "b.json", {"id": "b"})
            self.assertEqual(main([str(left), str(right), "--quiet"]), 1)

    def test_exit_code_zero_for_matching_documents(self):
        with tempfile.TemporaryDirectory() as tmp:
            left = self._write(tmp, "a.json", {"entries": [1]})
            right = self._write(tmp, "b.json", {"entries": [1]})
            self.assertEqual(main([str(left), str(right), "--quiet"]), 0)

    def test_exit_code_two_for_broken_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "broken.json"
            broken.write_text("{", encoding="utf-8")
            good = self._write(tmp, "good.json", {})
            self.assertEqual(main([str(broken), str(good)]), 2)
