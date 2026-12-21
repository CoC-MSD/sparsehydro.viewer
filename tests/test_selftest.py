"""The installation self-test (also run on the frozen build by the release workflow)."""

from __future__ import annotations

import pytest

from sparsehydro_viewer.__main__ import main


@pytest.mark.slow
def test_self_test_passes_and_writes_a_report(tmp_path, qapp) -> None:
    report = tmp_path / "report.txt"
    code = main(["--self-test", str(report)])
    text = report.read_text(encoding="utf-8")
    assert code == 0, text
    assert text.startswith("sparsehydro-viewer self-test: PASSED")
    for check in ("unit hydrographs", "multi-objective optimizer installed", "calibration worker, NSGA-II (pymoo)",
                  "project file", "main window"):
        assert f"] {check} (" in text


def test_a_failing_check_fails_the_self_test(tmp_path, monkeypatch) -> None:
    from sparsehydro_viewer import selftest

    r = selftest._Report()
    r.check("broken", lambda: 1 / 0)
    r.check("optional", lambda: __import__("platypus_not_installed"), optional=True)
    assert r.failed == 1
    assert r.lines[0].startswith("[       FAIL] broken") and "ZeroDivisionError" in r.lines[0]
    assert r.lines[1].startswith("[unavailable] optional")


def test_the_report_names_the_check_that_was_running(tmp_path) -> None:
    from sparsehydro_viewer import selftest

    path = tmp_path / "report.txt"
    r = selftest._Report(path)
    seen: list[str] = []
    r.check("first", lambda: "fine")
    r.check("second", lambda: seen.append(path.read_text(encoding="utf-8")) or "fine")
    # a process that dies inside "second" leaves this report behind
    assert seen[0].startswith("sparsehydro-viewer self-test: INCOMPLETE, stopped in: second")
    assert "] first (" in seen[0]


def test_an_error_outside_the_checks_still_writes_a_report(tmp_path, monkeypatch) -> None:
    from sparsehydro_viewer import selftest

    monkeypatch.setattr(selftest, "synthetic_frame", lambda: 1 / 0)
    report = tmp_path / "report.txt"
    assert selftest.run_self_test(report) == 1
    text = report.read_text(encoding="utf-8")
    assert text.startswith("sparsehydro-viewer self-test: FAILED")
    assert "self-test aborted" in text and "ZeroDivisionError" in text
    assert not (tmp_path / "report.txt.crash.txt").exists()  # no native crash, no crash file


def test_qt_messages_reach_the_report_as_they_arrive(tmp_path) -> None:
    from PySide6.QtCore import qWarning

    from sparsehydro_viewer import selftest

    path = tmp_path / "report.txt"
    r = selftest._Report(path)
    previous = selftest._install_qt_handler(r.qt_message)
    try:
        qWarning("platform plugin not found")  # a fatal one would end the process right after the handler
    finally:
        selftest._install_qt_handler(previous)
    text = path.read_text(encoding="utf-8")
    assert "Qt messages:\n  warning: platform plugin not found" in text
