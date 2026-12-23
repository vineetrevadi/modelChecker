"""Run inside Maya (Script Editor > Python tab > open this file > run). It starts a new scene."""
import os
import tempfile

import maya.cmds as cmds

from modelChecker import modelChecker_commands as mcc
from modelChecker import unreal_export


def cube(name, history=False):
    return cmds.polyCube(name=name, constructionHistory=history)[0]


def report(label, expected, actual):
    print("{}  {}: expected {}, got {}".format(
        "PASS" if expected == actual else "FAIL", label, expected, actual))


def run():
    if cmds.file(query=True, modified=True):
        raise RuntimeError("Save your scene first: this test opens a new one")
    cmds.file(new=True)

    clean = cube("SM_Clean")
    history = cube("SM_History", history=True)
    moved = cube("SM_Moved")
    cmds.move(5, 0, 0, moved)
    no_uvs = cube("SM_NoUVs")
    cmds.polyMapDel(no_uvs + ".f[*]")
    cmds.delete(no_uvs, constructionHistory=True)

    for node, expected in [(clean, []), (history, ["history"]),
                           (moved, ["unfrozenTransforms"]), (no_uvs, ["missingUVs"])]:
        report(node, expected, sorted(unreal_export.run_checks([node])))

    target = os.path.join(tempfile.mkdtemp(), "SM_Clean.fbx")
    cmds.select(history)
    unreal_export.export_selected(target)
    report("a failing asset is not exported", False, os.path.isfile(target))
    cmds.select(clean)
    unreal_export.export_selected(target)
    report("a clean asset is exported", True, os.path.isfile(target))

    # These check the original code. A FAIL here is a real bug for you to fix.
    uuid = cmds.ls(clean, uuid=True)[0]
    report("_getNodeName returns a name, not an ID", clean, mcc._getNodeName(uuid))
    group = cmds.group(empty=True, name="EmptyGroup")
    try:
        result = mcc.shaders([cmds.ls(group, uuid=True)[0]], None)[1]
    except Exception as exc:
        result = "crash: {}".format(exc)
    report("shaders check copes with an empty group", [], result)


run()
