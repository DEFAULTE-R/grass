# SPDX-FileCopyrightText: 2027 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Read CSV records produced by database selection tools."""

import csv


def read_attribute_records(stream, encoding, on_decode_error):
    """Yield complete records from a binary stream, warning once on bad encoding."""

    bad_encoding = False

    def decoded_lines():
        nonlocal bad_encoding
        for line in stream:
            try:
                yield line.decode(encoding)
            except UnicodeDecodeError:
                bad_encoding = True
                yield line.decode(encoding, errors="replace")

    reader = csv.reader(decoded_lines(), strict=True)
    warned = False
    while True:
        # DB text fields can exceed the CSV reader's default size limit.
        # Restore the process-wide setting before yielding a row to the GUI.
        previous_limit = csv.field_size_limit()
        csv.field_size_limit(max(previous_limit, 2**31 - 1))
        try:
            record = next(reader, None)
        finally:
            csv.field_size_limit(previous_limit)

        if bad_encoding and not warned:
            warned = True
            on_decode_error()
        if record is None:
            break
        # A single NULL field is written as an empty line by the database tools.
        yield record or [""]
