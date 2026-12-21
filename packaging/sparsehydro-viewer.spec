# PyInstaller spec: one-folder build (keeps Qt/PySide6 as replaceable shared libraries, as the LGPL expects).
# Build:  pyinstaller packaging/sparsehydro-viewer.spec --noconfirm
# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

hidden = collect_submodules("sparsehydro_viewer") + collect_submodules("sparsehydro") + [
    "pymoo.algorithms.moo.nsga2",
    "pymoo.operators.crossover.sbx",
    "pymoo.operators.mutation.pm",
] + collect_submodules("pyogrio")
# The application's icons (sparsehydro_viewer/resources) are package data, which PyInstaller bundles only when
# asked: without them the main window cannot be built and the program stops at start-up.
app_data = collect_data_files("sparsehydro_viewer")
# GIS import (gis extra): GDAL's and PROJ's data files travel with their wheels.
gis_data = collect_data_files("pyogrio") + collect_data_files("pyproj")


def installed_metadata(*names):
    """Package metadata that libraries read at import time and PyInstaller does not spot on its own."""
    out = []
    for name in names:
        try:
            out += copy_metadata(name)
        except Exception:  # not installed: whatever needs it reports itself unavailable
            pass
    return out


# moocore (pymoo's hypervolume) reads its own version at import through an alias PyInstaller misses; without
# the metadata the import fails, sparsehydro takes that for "pymoo not installed" and the pymoo solver is lost.
metadata = installed_metadata("moocore")

# torch is a declared dependency of sparsehydro but unused by the viewer; platypus is GPL-3.0 (see
# THIRD_PARTY_NOTICES.md); the remaining Qt modules are not used by the application.
excludes = [
    "torch", "platypus", "tkinter", "matplotlib", "IPython", "notebook", "streamlit",
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.Qt3DCore", "PySide6.QtMultimedia",
    "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtPdf",
]

a = Analysis(
    ["launcher.py"],
    pathex=[],
    hiddenimports=hidden,
    excludes=excludes,
    datas=[("../THIRD_PARTY_NOTICES.md", "."), ("../LICENSE", ".")] + app_data + gis_data + metadata,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="sparsehydro-viewer",
    console=False,
    icon="app.ico",  # built by packaging/make_icon.py
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="sparsehydro-viewer")
