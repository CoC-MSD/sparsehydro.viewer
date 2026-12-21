"""Garbage collection runs on the GUI thread only (``services/gui_gc.py``)."""

from __future__ import annotations

import gc
import threading
import weakref

from sparsehydro_viewer.app import create_app
from sparsehydro_viewer.services.gui_gc import GuiThreadGarbageCollector, install_gui_thread_gc


class _Cycle:
    """An object only the cyclic collector can free; records the thread that freed it."""

    freed_on: list[int] = []

    def __init__(self) -> None:
        self.me = self

    def __del__(self) -> None:
        _Cycle.freed_on.append(threading.get_ident())


def test_the_application_collects_on_the_gui_thread_only(qapp) -> None:
    assert create_app() is qapp
    assert install_gui_thread_gc(qapp) is install_gui_thread_gc(qapp)  # one collector per application
    assert not gc.isenabled()


def test_a_cycle_left_on_a_worker_thread_is_freed_on_the_gui_thread(qapp, qtbot) -> None:
    install_gui_thread_gc(qapp)
    _Cycle.freed_on.clear()
    refs: list[weakref.ref] = []
    held: list[list] = []

    def worker() -> None:
        refs.append(weakref.ref(_Cycle()))
        # Far more allocations than generation 0's threshold: automatic collection would run here, now. They
        # stay alive so that the GUI thread's collector finds the threshold passed too.
        held.extend([] for _ in range(20 * gc.get_threshold()[0]))

    t = threading.Thread(target=worker)
    t.start()
    t.join()
    assert refs[0]() is not None  # not collected on the worker
    qtbot.waitUntil(lambda: refs[0]() is None, timeout=5000)
    assert _Cycle.freed_on == [threading.get_ident()]


def test_stopping_the_collector_restores_automatic_collection(qapp) -> None:
    gc.enable()
    try:
        collector = GuiThreadGarbageCollector(qapp)
        assert not gc.isenabled()
        collector.stop()
        assert gc.isenabled() and not collector.timer.isActive()
    finally:
        gc.disable()  # the session's collector (tests/gui/conftest.py) keeps it off
