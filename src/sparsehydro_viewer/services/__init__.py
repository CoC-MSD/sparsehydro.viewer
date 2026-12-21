"""Background execution: thread-pool jobs, calibration processes, live evaluation, and garbage collection
kept on the GUI thread so that background threads never free Qt objects."""

from .calibration import CalibrationService
from .gui_gc import GuiThreadGarbageCollector, install_gui_thread_gc
from .jobs import CancelToken, JobContext, JobManager
from .live import LiveEvaluationService, LiveResult

__all__ = ["CalibrationService", "CancelToken", "GuiThreadGarbageCollector", "JobContext", "JobManager",
           "LiveEvaluationService", "LiveResult", "install_gui_thread_gc"]
