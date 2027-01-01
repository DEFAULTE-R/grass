# SPDX-FileCopyrightText: 2027 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for database attribute record parsing."""

import csv
from io import BytesIO
from pathlib import Path

import pytest


@pytest.fixture
def read_records(monkeypatch):
    """Import the parser without requiring a GUI or a GRASS session."""
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))
    from dbmgr.records import read_attribute_records  # noqa: PLC0415

    return read_attribute_records


def test_multiline_text(read_records):
    """Newlines, quotes and delimiters in text do not split records."""
    data = b'1,"{\n  ""a"": ""10"",\n  ""b"": ""20""\n}"\n2,"next"\n'
    assert list(read_records(BytesIO(data), "utf-8", lambda: None)) == [
        ["1", '{\n  "a": "10",\n  "b": "20"\n}'],
        ["2", "next"],
    ]


def test_ordinary_records(read_records):
    """Numbers, empty fields, separators, whitespace and CRLF are preserved."""
    data = b'1,"  text,{_sep_}  ",\r\n2,"",3.5\r\n'
    assert list(read_records(BytesIO(data), "utf-8", lambda: None)) == [
        ["1", "  text,{_sep_}  ", ""],
        ["2", "", "3.5"],
    ]


def test_single_null_column(read_records):
    """A NULL value in a one-column result is a record, not end of file."""
    data = b'\n"next"\n'
    assert list(read_records(BytesIO(data), "utf-8", lambda: None)) == [
        [""],
        ["next"],
    ]


def test_encoding_errors(read_records):
    """Invalid bytes warn once without dropping either affected record."""
    warnings = []
    data = b'1,"bad \xff"\n2,"bad \xfe"\n3,"valid"\n'
    assert list(
        read_records(BytesIO(data), "utf-8", lambda: warnings.append(True))
    ) == [
        ["1", "bad \ufffd"],
        ["2", "bad \ufffd"],
        ["3", "valid"],
    ]
    assert warnings == [True]


def test_large_text_field(read_records):
    """Long database text does not hit the default CSV field size limit."""
    previous_limit = csv.field_size_limit()
    value = "x" * (128 * 1024 + 1)
    records = read_records(BytesIO(f'1,"{value}"\n'.encode()), "utf-8", lambda: None)
    assert next(records) == ["1", value]
    assert csv.field_size_limit() == previous_limit
    assert list(records) == []
