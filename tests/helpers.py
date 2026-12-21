"""Test helpers."""

from __future__ import annotations

from typing import Any

from sparsehydro_viewer.core.catalog import ModelSpec, ParameterState


def spec_for(kind: str, options: dict[str, Any] | None = None,
             parameters: dict[str, ParameterState] | None = None, label: str = "") -> ModelSpec:
    """Model spec from the first project format's ``kind``/``options`` (converted to a component tree).

    ``"abstraction-uh"`` -> excess-uh (default peak-tail UH), ``"rdii"`` -> RDII with ``n_triangles``
    RTK triangles, a UH key -> that UH applied directly to rain.
    """
    spec = ModelSpec.from_dict({"kind": kind, "options": options or {}, "label": label})
    spec.parameters = dict(parameters or {})
    return spec


def close_main_window(win: Any) -> None:
    """Close a test's main window without a "Save changes?" prompt.

    Calibrations are stopped and background jobs finished before the project is marked unchanged: stopping a
    run updates the project and marks it changed again, so clearing the flag first left the window asking to
    save on close, a question nobody answers in an offscreen run.
    """
    win.ctx.calibration.shutdown()
    win.ctx.jobs.wait(20000)
    win.ctx.session.set_dirty(False)
    win.close()
    win.deleteLater()
