from __future__ import annotations

from typing import Any

import pytest
from PySide6.QtCore import QCoreApplication, QSettings
from PySide6.QtWidgets import QDialog, QFileDialog, QInputDialog, QMessageBox

_OK = QMessageBox.StandardButton.Ok
_CANCEL = QMessageBox.StandardButton.Cancel

#: Modal dialogs and what the guard answers in place of a user: always "cancel" or "no choice".
_DIALOGS: dict[type, dict[str, Any]] = {
    QMessageBox: {"question": _CANCEL, "warning": _OK, "critical": _OK, "information": _OK, "about": None,
                  "aboutQt": None},
    QFileDialog: {"getOpenFileName": ("", ""), "getOpenFileNames": ([], ""), "getSaveFileName": ("", ""),
                  "getExistingDirectory": ""},
    QInputDialog: {"getText": ("", False), "getInt": (0, False), "getDouble": (0.0, False),
                   "getItem": ("", False), "getMultiLineText": ("", False)},
}


@pytest.fixture(scope="session", autouse=True)
def gui_thread_gc(qapp):
    """Collect reference cycles on the GUI thread only, as the application does (``services/gui_gc.py``).

    Without it, a background thread (a job, the live evaluator) that happens to trigger a collection frees
    Qt objects left in cycles by earlier tests, outside the GUI thread: the run crashes, or deadlocks when
    the GUI thread is deleting Qt objects at the same moment.
    """
    from sparsehydro_viewer.services.gui_gc import install_gui_thread_gc

    collector = install_gui_thread_gc(qapp)
    yield collector
    collector.stop()


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path, qapp):
    """Keep QSettings (recent files, window state, theme) out of the user's real settings."""
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    QCoreApplication.setOrganizationName("sparsehydro-tests")
    QCoreApplication.setApplicationName("viewer-tests")
    yield


@pytest.fixture(autouse=True)
def no_unanswered_dialogs(monkeypatch):
    """Fail a test that opens a modal dialog it did not stub, instead of hanging the run.

    Offscreen, a modal dialog waits for a click that never comes, and pytest-timeout cannot always interrupt
    Qt's nested event loop, so the whole run stalls until CI cancels it hours later. Here every such dialog
    is answered with "cancel" at once and the test fails afterwards, naming the dialog. A test that expects a
    dialog stubs it itself (``monkeypatch.setattr(QMessageBox, "question", ...)``), which replaces this guard.
    """
    opened: list[str] = []

    def answer(owner: str, name: str, reply: Any):
        def refuse(*args: Any, **kwargs: Any) -> Any:
            texts = [a for a in args if isinstance(a, str)]
            opened.append(f"{owner}.{name}{tuple(texts)}")
            return reply

        return staticmethod(refuse)

    for cls, replies in _DIALOGS.items():
        for name, reply in replies.items():
            monkeypatch.setattr(cls, name, answer(cls.__name__, name, reply))

    def refuse_exec(dialog: QDialog, *args: Any, **kwargs: Any) -> int:
        opened.append(f"{type(dialog).__name__}.exec({dialog.windowTitle()!r})")
        return QDialog.DialogCode.Rejected.value

    for cls in (QDialog, QMessageBox):  # QMessageBox binds its own exec()
        monkeypatch.setattr(cls, "exec", refuse_exec)
    yield
    if opened:
        pytest.fail("modal dialog(s) opened without a stub (answered 'cancel'): " + "; ".join(opened),
                    pytrace=False)
