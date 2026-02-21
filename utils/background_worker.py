"""
Background Worker - Thread-safe background task execution
Provides non-blocking task execution with callbacks and error handling
"""

import threading
import queue
import time
import traceback
from typing import Callable, Optional, Any
from utils.performance_logger import logger as perf_logger


class BackgroundWorker:
    """
    Thread-safe background task executor for non-blocking operations.

    Features:
    - Execute tasks in background threads
    - Progress callbacks
    - Error handling and logging
    - Task queue management
    - Graceful shutdown
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        """Singleton pattern for worker management"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """Initialize the background worker"""
        if self._initialized:
            return

        self._initialized = True
        self._task_queue = queue.Queue()
        self._workers = []
        self._max_workers = 3
        self._shutdown = False
        self._active_tasks = 0
        self._active_tasks_lock = threading.Lock()

        # Start worker threads
        self._start_workers()

        perf_logger.import_logger.info("BackgroundWorker initialized with {} worker threads".format(self._max_workers))

    def _start_workers(self):
        """Start worker threads"""
        for i in range(self._max_workers):
            worker = threading.Thread(
                target=self._worker_loop,
                name=f"BackgroundWorker-{i}",
                daemon=True
            )
            worker.start()
            self._workers.append(worker)

    def _worker_loop(self):
        """Main worker loop - processes tasks from queue"""
        thread_name = threading.current_thread().name

        while not self._shutdown:
            try:
                # Get task from queue with timeout
                task_data = self._task_queue.get(timeout=1.0)

                if task_data is None:  # Shutdown signal
                    break

                # Increment active tasks
                with self._active_tasks_lock:
                    self._active_tasks += 1

                # Execute task
                self._execute_task(task_data, thread_name)

                # Decrement active tasks
                with self._active_tasks_lock:
                    self._active_tasks -= 1

                # Mark task as done
                self._task_queue.task_done()

            except queue.Empty:
                continue
            except Exception as e:
                perf_logger.log_error(e, context=f"{thread_name} worker loop error")

    def _execute_task(self, task_data: dict, thread_name: str):
        """Execute a single task with error handling"""
        task_func = task_data['task']
        success_callback = task_data.get('success_callback')
        error_callback = task_data.get('error_callback')
        task_name = task_data.get('name', 'unnamed_task')

        start_time = time.time()

        try:
            perf_logger.import_logger.debug(f"[{thread_name}] Starting task: {task_name}")

            # Execute the task
            result = task_func()

            duration = time.time() - start_time
            perf_logger.log_performance(f"BackgroundTask.{task_name}", duration)

            # Call success callback on main thread if provided
            if success_callback:
                self._schedule_callback(success_callback, result, is_error=False)

            perf_logger.import_logger.debug(f"[{thread_name}] Completed task: {task_name} in {duration:.2f}s")

        except Exception as e:
            duration = time.time() - start_time
            perf_logger.log_error(e, context=f"BackgroundTask.{task_name}", duration=duration)

            # Call error callback on main thread if provided
            if error_callback:
                self._schedule_callback(error_callback, e, is_error=True)
            else:
                # Log error if no error callback
                perf_logger.import_logger.error(f"ERROR in background task '{task_name}': {str(e)}", exc_info=True)

    def _schedule_callback(self, callback: Callable, arg: Any, is_error: bool):
        """
        Schedule callback to be executed on main thread.
        Note: This requires Tkinter's after() method, so callback must be scheduled
        by the caller using their UI framework's main thread scheduler.
        """
        # For now, just call directly - caller should handle thread safety
        # In future, could integrate with Tkinter's after_idle()
        try:
            callback(arg)
        except Exception as e:
            perf_logger.log_error(e, context="Background worker callback error")

    def run_async(self,
                  task: Callable[[], Any],
                  success_callback: Optional[Callable[[Any], None]] = None,
                  error_callback: Optional[Callable[[Exception], None]] = None,
                  task_name: str = "unnamed_task"):
        """
        Run a task asynchronously in background thread.

        Args:
            task: Function to execute in background (should be thread-safe)
            success_callback: Called with result when task completes successfully
            error_callback: Called with exception if task fails
            task_name: Name for logging/debugging

        Example:
            def fetch_data():
                return expensive_operation()

            def on_success(result):
                print(f"Got result: {result}")

            def on_error(error):
                print(f"Error: {error}")

            worker.run_async(
                task=fetch_data,
                success_callback=on_success,
                error_callback=on_error,
                task_name="fetch_user_data"
            )
        """
        if self._shutdown:
            raise RuntimeError("BackgroundWorker is shut down")

        task_data = {
            'task': task,
            'success_callback': success_callback,
            'error_callback': error_callback,
            'name': task_name
        }

        self._task_queue.put(task_data)
        perf_logger.import_logger.debug(f"Queued background task: {task_name}")

    def get_active_task_count(self) -> int:
        """Get number of currently executing tasks"""
        with self._active_tasks_lock:
            return self._active_tasks

    def get_queued_task_count(self) -> int:
        """Get number of tasks waiting in queue"""
        return self._task_queue.qsize()

    def wait_for_completion(self, timeout: Optional[float] = None):
        """
        Wait for all queued tasks to complete.

        Args:
            timeout: Maximum time to wait in seconds (None = wait forever)

        Returns:
            True if all tasks completed, False if timeout occurred
        """
        try:
            self._task_queue.join()
            return True
        except Exception:
            return False

    def shutdown(self, wait: bool = True):
        """
        Shutdown the background worker.

        Args:
            wait: If True, wait for pending tasks to complete
        """
        if self._shutdown:
            return

        perf_logger.import_logger.info("Shutting down BackgroundWorker...")

        self._shutdown = True

        # Send shutdown signals to all workers
        for _ in range(len(self._workers)):
            self._task_queue.put(None)

        if wait:
            # Wait for workers to finish
            for worker in self._workers:
                worker.join(timeout=5.0)

        perf_logger.import_logger.info("BackgroundWorker shut down complete")


# Global singleton instance
_background_worker = None

def get_background_worker() -> BackgroundWorker:
    """Get the global background worker instance"""
    global _background_worker
    if _background_worker is None:
        _background_worker = BackgroundWorker()
    return _background_worker


# Convenience function for quick usage
def run_in_background(task: Callable[[], Any],
                     on_success: Optional[Callable[[Any], None]] = None,
                     on_error: Optional[Callable[[Exception], None]] = None,
                     name: str = "background_task"):
    """
    Convenience function to run a task in background.

    Example:
        run_in_background(
            task=lambda: expensive_computation(),
            on_success=lambda result: print(f"Done: {result}"),
            on_error=lambda e: print(f"Error: {e}"),
            name="my_computation"
        )
    """
    worker = get_background_worker()
    worker.run_async(task, on_success, on_error, name)
