"""Dynamic maximum smoothing window for the events overview curve."""

from types import SimpleNamespace

import pandas as pd
import pytest

from sparsehydro_viewer.core.events import (
    SAVGOL_WIN_MAX,
    WIN_MAX_CEILING,
    dynamic_win_max,
    event_options,
)


def _event(hours: float) -> SimpleNamespace:
    start = pd.Timestamp("2024-01-01")
    return SimpleNamespace(start_datetime=start, end_datetime=start + pd.Timedelta(hours=hours))


STEP = 5 / 60  # 5-minute data


def test_no_events_keeps_default():
    assert dynamic_win_max([], STEP) == SAVGOL_WIN_MAX


def test_short_storms_never_shrink_below_default():
    assert dynamic_win_max([_event(6)], STEP) == SAVGOL_WIN_MAX


def test_scales_with_longest_event():
    # 54 h / 4.5 = 12 h = 144 samples of 5 min (the LC-CL-056 target in Hydrology-Viewer)
    assert dynamic_win_max([_event(10), _event(54)], STEP) == 144


def test_ratio_controls_window():
    assert dynamic_win_max([_event(54)], STEP, ratio=9.0) == 72


def test_ceiling():
    assert dynamic_win_max([_event(10_000)], STEP) == WIN_MAX_CEILING


@pytest.mark.parametrize("dt, ratio", [(0.0, 4.5), (-1.0, 4.5), (STEP, 0.0)])
def test_degenerate_inputs_fall_back(dt, ratio):
    assert dynamic_win_max([_event(54)], dt, ratio) == SAVGOL_WIN_MAX


def test_options_exposed():
    names = {o.name: o for o in event_options()}
    # Off by default: a saved project draws the curve it was saved with.
    assert names["dynamic_smoothing"].default is False
    assert names["smoothing_storm_ratio"].default == 4.5
    assert names["smoothing_storm_ratio"].enabled_by == "dynamic_smoothing"


def _spans(events):
    return [(pd.Timestamp(e.start_datetime), pd.Timestamp(e.end_datetime)) for e in events]


def test_dynamic_smoothing_changes_only_the_displayed_curve(sample_frame):
    import numpy as np

    from sparsehydro_viewer.core.events import run_event_analysis

    off = run_event_analysis(sample_frame, {"uh": "gamma-uh"})
    on = run_event_analysis(sample_frame, {"uh": "gamma-uh", "dynamic_smoothing": True})

    assert off.display_savgol is None and off.displayed_savgol is off.savgol
    assert off.display_win_max == SAVGOL_WIN_MAX
    assert off.smoothing_label == "Smoothed (variable SavGol)"
    assert on.display_win_max > SAVGOL_WIN_MAX  # the sample's longest storm asks for a wider window
    assert on.displayed_savgol is on.display_savgol
    assert on.smoothing_label == f"Smoothed for display (window up to {on.display_win_max * on.dt_hours:.3g} h)"
    # Detection, its smoothing and every fit are those of the default window ...
    assert _spans(on.global_events) == _spans(off.global_events)
    assert _spans(on.sub_events) == _spans(off.sub_events)
    np.testing.assert_array_equal(on.savgol.smoothed, off.savgol.smoothed)
    pd.testing.assert_frame_equal(on.comparison_table(), off.comparison_table())
    # ... and only the drawn curve is wider.
    assert on.display_savgol.windows.max() > on.savgol.windows.max()
    assert not np.allclose(on.display_savgol.smoothed, on.savgol.smoothed)


def test_short_storms_draw_detection_smoothing(sample_frame):
    from sparsehydro_viewer.core.events import run_event_analysis

    # A ratio this large keeps the scaled window at the floor: no second curve is made.
    a = run_event_analysis(sample_frame, {"uh": "gamma-uh", "dynamic_smoothing": True, "smoothing_storm_ratio": 24.0})
    assert a.display_win_max == SAVGOL_WIN_MAX
    assert a.display_savgol is None and a.smoothing_label == "Smoothed (variable SavGol)"
