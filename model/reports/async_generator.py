"""
Async Report Generator
Handles background report generation with progress callbacks
Prevents UI thread blocking for large reports
"""
import threading
from queue import Queue, Empty
from typing import Dict, Callable, Optional, Any
from enum import Enum
from dataclasses import dataclass


class ReportStatus(Enum):
    """Report generation status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ReportProgress:
    """Progress information for report generation"""
    status: ReportStatus
    progress: float  # 0.0 to 1.0
    message: str
    result: Optional[Dict] = None
    error: Optional[str] = None


class AsyncReportGenerator:
    """
    Generates reports in background thread with progress callbacks.

    Usage:
        def on_progress(progress: ReportProgress):
            print(f"{progress.progress*100:.0f}% - {progress.message}")

        def on_complete(progress: ReportProgress):
            if progress.status == ReportStatus.COMPLETED:
                display_report(progress.result)

        generator = AsyncReportGenerator()
        task_id = generator.generate_async(
            report_class=ProfitLossReport,
            db_path=db_path,
            on_progress=on_progress,
            on_complete=on_complete,
            date_from='2024-01-01',
            date_to='2024-12-31'
        )
    """

    def __init__(self):
        self._tasks: Dict[str, dict] = {}
        self._task_counter = 0
        self._lock = threading.Lock()

    def generate_async(
        self,
        report_class: type,
        db_path: str,
        on_progress: Optional[Callable[[ReportProgress], None]] = None,
        on_complete: Optional[Callable[[ReportProgress], None]] = None,
        **report_kwargs
    ) -> str:
        """
        Generate a report asynchronously.

        Args:
            report_class: The report class to instantiate
            db_path: Database path
            on_progress: Callback for progress updates
            on_complete: Callback when generation completes
            **report_kwargs: Additional arguments for report constructor

        Returns:
            Task ID string
        """
        with self._lock:
            self._task_counter += 1
            task_id = f"report_{self._task_counter}"

        # Create task entry
        self._tasks[task_id] = {
            'status': ReportStatus.PENDING,
            'thread': None,
            'cancel_event': threading.Event(),
            'result': None,
            'error': None
        }

        # Start background thread
        thread = threading.Thread(
            target=self._generate_worker,
            args=(task_id, report_class, db_path, on_progress,
                  on_complete, report_kwargs),
            daemon=True
        )
        self._tasks[task_id]['thread'] = thread
        thread.start()

        return task_id

    def _generate_worker(
        self,
        task_id: str,
        report_class: type,
        db_path: str,
        on_progress: Optional[Callable],
        on_complete: Optional[Callable],
        report_kwargs: dict
    ):
        """Worker thread for report generation"""
        task = self._tasks[task_id]

        def send_progress(progress: float, message: str):
            """Helper to send progress updates"""
            if on_progress:
                on_progress(ReportProgress(
                    status=ReportStatus.RUNNING,
                    progress=progress,
                    message=message
                ))

        try:
            task['status'] = ReportStatus.RUNNING
            send_progress(0.0, "Initializing report...")

            # Check for cancellation
            if task['cancel_event'].is_set():
                task['status'] = ReportStatus.CANCELLED
                return

            send_progress(0.1, "Creating report instance...")

            # Create report instance
            report = report_class(db_path, **report_kwargs)

            # Check for cancellation
            if task['cancel_event'].is_set():
                task['status'] = ReportStatus.CANCELLED
                return

            send_progress(0.3, "Generating report data...")

            # Generate the report
            results = report.generate()

            # Check for cancellation
            if task['cancel_event'].is_set():
                task['status'] = ReportStatus.CANCELLED
                return

            send_progress(0.8, "Processing results...")

            # Store results
            task['result'] = results
            task['status'] = ReportStatus.COMPLETED

            send_progress(1.0, "Report complete")

            # Call completion callback
            if on_complete:
                on_complete(ReportProgress(
                    status=ReportStatus.COMPLETED,
                    progress=1.0,
                    message="Report generation completed",
                    result=results
                ))

        except Exception as e:
            task['status'] = ReportStatus.FAILED
            task['error'] = str(e)

            if on_complete:
                on_complete(ReportProgress(
                    status=ReportStatus.FAILED,
                    progress=0.0,
                    message=f"Report generation failed: {e}",
                    error=str(e)
                ))

    def cancel(self, task_id: str) -> bool:
        """
        Cancel a running report generation.

        Args:
            task_id: Task ID to cancel

        Returns:
            True if cancellation was requested
        """
        if task_id in self._tasks:
            self._tasks[task_id]['cancel_event'].set()
            return True
        return False

    def get_status(self, task_id: str) -> Optional[ReportProgress]:
        """
        Get the current status of a task.

        Args:
            task_id: Task ID to check

        Returns:
            ReportProgress or None if task not found
        """
        if task_id not in self._tasks:
            return None

        task = self._tasks[task_id]
        return ReportProgress(
            status=task['status'],
            progress=1.0 if task['status'] == ReportStatus.COMPLETED else 0.0,
            message=str(task['status'].value),
            result=task.get('result'),
            error=task.get('error')
        )

    def get_result(self, task_id: str, timeout: float = None) -> Optional[Dict]:
        """
        Get the result of a completed task.
        Optionally waits for completion.

        Args:
            task_id: Task ID
            timeout: Optional timeout in seconds

        Returns:
            Report results or None
        """
        if task_id not in self._tasks:
            return None

        task = self._tasks[task_id]
        thread = task.get('thread')

        if thread and thread.is_alive() and timeout:
            thread.join(timeout)

        return task.get('result')

    def cleanup(self, task_id: str):
        """Remove a task from tracking"""
        if task_id in self._tasks:
            del self._tasks[task_id]

    def cleanup_completed(self):
        """Remove all completed tasks"""
        completed = [
            tid for tid, task in self._tasks.items()
            if task['status'] in (ReportStatus.COMPLETED,
                                  ReportStatus.FAILED,
                                  ReportStatus.CANCELLED)
        ]
        for tid in completed:
            del self._tasks[tid]


# Global instance
_async_generator: Optional[AsyncReportGenerator] = None


def get_async_generator() -> AsyncReportGenerator:
    """Get the global async generator instance"""
    global _async_generator
    if _async_generator is None:
        _async_generator = AsyncReportGenerator()
    return _async_generator


def generate_report_async(
    report_class: type,
    db_path: str,
    on_progress: Optional[Callable[[ReportProgress], None]] = None,
    on_complete: Optional[Callable[[ReportProgress], None]] = None,
    **report_kwargs
) -> str:
    """
    Convenience function to generate a report asynchronously.

    Returns:
        Task ID string
    """
    generator = get_async_generator()
    return generator.generate_async(
        report_class=report_class,
        db_path=db_path,
        on_progress=on_progress,
        on_complete=on_complete,
        **report_kwargs
    )
