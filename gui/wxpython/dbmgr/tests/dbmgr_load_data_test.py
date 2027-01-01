# SPDX-FileCopyrightText: 2027 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Regression tests for loading attribute tables in the GUI."""

import pytest

import grass.script as gs


@pytest.mark.parametrize("use_sql", [False, True])
def test_load_multiline_attributes(gui_session, wx_app, use_sql):
    """Both vector selection and explicit SQL preserve multiline text."""
    import wx  # noqa: PLC0415
    from dbmgr.base import Log, VirtualAttributeList  # noqa: PLC0415
    from dbmgr.vinfo import VectorDBInfo  # noqa: PLC0415

    name = f"multiline_attributes_{int(use_sql)}"
    gs.write_command(
        "v.in.ascii",
        input="-",
        output=name,
        flags="t",
        stdin="0|0\n1|1\n",
        env=gui_session.env,
    )
    gs.run_command(
        "v.db.addtable", map=name, columns="note varchar(1000)", env=gui_session.env
    )
    frame = wx.Frame(None)
    try:
        attributes = VirtualAttributeList(
            frame, Log(None), {"mapDBInfo": VectorDBInfo(name)}, 1, {}
        )
        gs.run_command(
            "db.execute",
            sql=f"UPDATE {name} SET note = '{{' || char(10) || '  \"a\": \"10\",' || "
            "char(10) || '  \"b\": \"20\"' || char(10) || '}' WHERE cat = 1",
            env=gui_session.env,
        )
        gs.run_command(
            "db.execute",
            sql=f"UPDATE {name} SET note = 'next' WHERE cat = 2",
            env=gui_session.env,
        )
        sql = f"SELECT cat, note FROM {name} ORDER BY cat" if use_sql else None
        attributes.LoadData(1, sql=sql)
        assert attributes.GetItemCount() == 2
        assert sorted(attributes.itemDataMap.values()) == [
            ["1", '{\n  "a": "10",\n  "b": "20"\n}'],
            ["2", "next"],
        ]
    finally:
        frame.Destroy()
