"""Exports the selection to FBX for Unreal, but only when the checks pass."""
import os

import maya.api.OpenMaya as om
import maya.cmds as cmds
import maya.mel as mel

import modelChecker.modelChecker_commands as mcc

UNREAL_CHECKS = ["history", "unfrozenTransforms", "missingUVs",
                 "lamina", "zeroAreaFaces", "noneManifoldEdges"]


def run_checks(nodes, checks=UNREAL_CHECKS):
    """Return {check name: errors} for the checks that failed."""
    uuids = [cmds.ls(node, uuid=True)[0] for node in nodes]
    meshes = om.MSelectionList()
    for node in nodes:
        if cmds.listRelatives(node, shapes=True, type="mesh", fullPath=True):
            meshes.add(node)
    failed = {}
    for check in checks:
        _, errors = getattr(mcc, check)(uuids, meshes)
        if errors:
            failed[check] = errors
    return failed


def export_selected(path):
    """Export the selection to path. Returns the failed checks; an empty dict means it was exported."""
    roots = cmds.ls(selection=True, type="transform", long=True)
    if not roots:
        raise ValueError("Select at least one object in object mode")
    children = cmds.listRelatives(roots, allDescendents=True, type="transform", fullPath=True) or []
    failed = run_checks(sorted(set(roots + children)))
    if failed:
        cmds.warning("Export blocked: " + ", ".join(failed))
        return failed

    path = path.replace("\\", "/")
    partial = path + ".partial.fbx"  # keeps the last good FBX if this export fails
    cmds.loadPlugin("fbxmaya", quiet=True)
    mel.eval("FBXResetExport")
    mel.eval("FBXExportSmoothingGroups -v true")
    mel.eval('FBXExport -f "{}" -s'.format(partial))
    if not os.path.isfile(partial):
        raise RuntimeError("Maya did not write " + partial)
    os.replace(partial, path)
    return {}
