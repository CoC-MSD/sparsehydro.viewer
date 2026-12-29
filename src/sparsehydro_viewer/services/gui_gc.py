"""Run Python's cyclic garbage collector on the GUI thread only.

Python collects reference cycles in whichever thread happens to allocate when a
generation fills up. In this application that is often a background thread (a
:class:`~sparsehydro_viewer.services.jobs.JobManager` job, the
:class:`~sparsehydro_viewer.services.live.LiveEvaluationService` worker), while
the cycles hold Qt objects: closed windows, cleared plot items, tree items.
Freeing those on a background thread deletes Qt objects outside the GUI thread,
which Qt does not allow. It crashes the process, or deadlocks it when the GUI
thread is deleting Qt objects of its own at the same moment (the worker holds
the GIL and waits for PySide's lock; the GUI thread holds the lock and waits for
the GIL). CI runs of the GUI tests hung this way until GitHub cancelled them.

:class:`GuiThreadGarbageCollector` turns automatic collection off and collects
on a GUI-thread timer instead, generation by generation with Python's own
thresholds (the approach pyqtgraph recommends). Reference counting still frees
everything outside cycles at once, in any thread.
"""

from __future__ import annotations

import gc

from PySide6.QtCore import QCoreApplication, QObject, QTimer
from shiboken6 import isValid

#: Milliseconds between checks of the collector's generation counts.
INTERVAL_MS = 500

_installed: GuiThreadGarbageCollector | None = None


class GuiThreadGarbageCollector(QObject):
    """Disable automatic garbage collection and collect on a GUI-thread timer.

    :param parent: Owner, normally the application; the collector lives as long as it does.
    :type parent: PySide6.QtCore.QObject | None
    :param interval_ms: Milliseconds between checks.
    :type interval_ms: int
    """

    def __init__(self, parent: QObject | None = None, interval_ms: int = INTERVAL_MS) -> None:
        super().__init__(parent)
        self.thresholds = gc.get_threshold()
        self._was_enabled = gc.isenabled()
        gc.disable()
        self.timer = QTimer(self)
        self.timer.setInterval(interval_ms)
        self.timer.timeout.connect(self.check)
        self.timer.start()

    def check(self) -> int:
        """Collect the generations whose counts passed their thresholds, as automatic collection would.

        :returns: Number of unreachable objects found.
        :rtype: int
        """
        counts = gc.get_count()
        found = 0
        for generation, (count, threshold) in enumerate(zip(counts, self.thresholds)):
            if threshold <= 0 or count <= threshold:
                break
            found += gc.collect(generation)
        return found

    def stop(self) -> None:
        """Stop the timer and give collection back to Python (as it was before this collector started)."""
        global _installed
        self.timer.stop()
        if self._was_enabled:
            gc.enable()
        if _installed is self:
            _installed = None


def install_gui_thread_gc(app: QCoreApplication) -> GuiThreadGarbageCollector:
    """Make garbage collection run on *app*'s thread only; calling it again returns the same collector.

    :param app: The application; call this from its (GUI) thread.
    :type app: PySide6.QtCore.QCoreApplication
    :returns: The installed collector.
    :rtype: GuiThreadGarbageCollector
    """
    global _installed
    if _installed is None or not isValid(_installed):  # not yet, or its application was deleted
        _installed = GuiThreadGarbageCollector(app)
    return _installed


__all__ = ["INTERVAL_MS", "GuiThreadGarbageCollector", "install_gui_thread_gc"]
