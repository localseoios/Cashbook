"""
Background Processing Utility
Handles long-running operations in background threads to keep UI responsive
"""

import queue
import threading
import time
import traceback
from tkinter import messagebox
from utils.performance_logger import logger


class BackgroundProcessor:
    """
    Manages background thread execution with progress callbacks and error handling
    """

    def __init__(self):
        self.current_thread = None
        self.is_running = False
        self.cancel_requested = False
        self.progress_queue = queue.Queue()
        self.result_queue = queue.Queue()

    def run_in_background(self, target_func, callback_on_complete=None,
                         callback_on_error=None, callback_on_progress=None, *args, **kwargs):
        """
        Run a function in a background thread

        Args:
            target_func: Function to run in background
            callback_on_complete: Function to call when complete (receives result)
            callback_on_error: Function to call on error (receives exception)
            callback_on_progress: Function to call for progress updates (receives progress dict)
            *args, **kwargs: Arguments to pass to target_func

        Returns:
            Thread object
        """
        if self.is_running:
            logger.import_logger.warning("Background process already running, cannot start new one")
            return None

        # Stored so check_results() (polled on the main thread via
        # tk_widget.after()) can invoke it — _handle_progress() runs on the
        # background thread and must never call this directly.
        self._progress_callback = callback_on_progress

        def thread_wrapper():
            """Wrapper that runs the target function and handles results"""
            self.is_running = True
            self.cancel_requested = False
            result = None
            error = None

            try:
                logger.performance_logger.info(f"Starting background task: {target_func.__name__}")
                start_time = time.time()

                # Add progress callback wrapper
                if callback_on_progress:
                    kwargs['progress_callback'] = lambda current, total, **kw: self._handle_progress(
                        current, total, **kw
                    )

                # Run the target function
                result = target_func(*args, **kwargs)

                duration = time.time() - start_time
                logger.performance_logger.info(
                    f"Background task completed: {target_func.__name__} in {duration:.2f}s"
                )

            except Exception as e:
                error = e
                logger.log_error(
                    e,
                    context=f"Background task: {target_func.__name__}",
                    args=str(args)[:200],
                    kwargs=str(kwargs)[:200]
                )

            finally:
                self.is_running = False

                # Queue the result or error for main thread to handle
                if error:
                    if callback_on_error:
                        self.result_queue.put(('error', error, callback_on_error))
                    else:
                        self.result_queue.put(('error', error, None))
                else:
                    if callback_on_complete:
                        self.result_queue.put(('success', result, callback_on_complete))
                    else:
                        self.result_queue.put(('success', result, None))

        # Start the thread
        self.current_thread = threading.Thread(target=thread_wrapper, daemon=True)
        self.current_thread.start()

        logger.import_logger.info(f"Background thread started: {target_func.__name__}")
        return self.current_thread

    def _handle_progress(self, current, total, **kwargs):
        """Handle progress updates from background thread"""
        progress_data = {
            'current': current,
            'total': total,
            'percentage': int((current / total * 100)) if total > 0 else 0,
            **kwargs
        }

        # Queue progress for the main thread to pick up via check_results()
        # — never call the UI callback directly, this runs on the
        # background thread.
        self.progress_queue.put(progress_data)

        # Check for cancellation
        return not self.cancel_requested

    def check_results(self, tk_widget=None):
        """
        Check for completed results and invoke callbacks
        Should be called periodically from main thread (e.g., using after())

        Args:
            tk_widget: Tkinter widget to use for after() scheduling

        Returns:
            True if still processing, False if done
        """
        # Process all queued progress updates on the main thread
        progress_callback = getattr(self, '_progress_callback', None)
        try:
            while True:
                progress_data = self.progress_queue.get_nowait()
                if progress_callback:
                    try:
                        progress_callback(progress_data)
                    except Exception as e:
                        logger.error_logger.error(f"Progress callback error: {e}")
        except queue.Empty:
            pass

        # Check for final result
        try:
            result_type, result_data, callback = self.result_queue.get_nowait()

            if result_type == 'error':
                if callback:
                    callback(result_data)
                else:
                    # Default error handler
                    error_msg = str(result_data)
                    logger.error_logger.error(f"Background task failed: {error_msg}")
                    if tk_widget:
                        messagebox.showerror(
                            "Operation Failed",
                            f"An error occurred:\n\n{error_msg}\n\n"
                            "Check the log file for details."
                        )
                return False  # Done

            elif result_type == 'success':
                if callback:
                    callback(result_data)
                return False  # Done

        except queue.Empty:
            # Still processing
            if self.is_running:
                # Schedule next check
                if tk_widget:
                    tk_widget.after(100, lambda: self.check_results(tk_widget))
                return True
            else:
                return False

        return self.is_running

    def cancel(self):
        """Request cancellation of current background task"""
        if self.is_running:
            logger.import_logger.info("Cancellation requested for background task")
            self.cancel_requested = True
            return True
        return False

    def is_cancelled(self):
        """Check if cancellation was requested (call from background thread)"""
        return self.cancel_requested

    def wait_for_completion(self, timeout=None):
        """Wait for current thread to complete"""
        if self.current_thread and self.current_thread.is_alive():
            self.current_thread.join(timeout)
            return not self.current_thread.is_alive()
        return True


class ProgressTracker:
    """
    Track progress of multi-step operations
    """

    def __init__(self, total_steps, callback=None):
        self.total_steps = total_steps
        self.current_step = 0
        self.step_name = ""
        self.callback = callback
        self.start_time = time.time()
        self.step_times = {}

    def start_step(self, step_name, step_total=None):
        """Start a new step"""
        if self.step_name:
            # Record time for previous step
            step_duration = time.time() - self.step_start_time
            self.step_times[self.step_name] = step_duration
            logger.performance_logger.info(f"Step '{self.step_name}' completed in {step_duration:.2f}s")

        self.current_step += 1
        self.step_name = step_name
        self.step_start_time = time.time()
        self.step_total = step_total or 0
        self.step_current = 0

        logger.import_logger.info(f"Step {self.current_step}/{self.total_steps}: {step_name}")

        if self.callback:
            self.callback({
                'step': self.current_step,
                'total_steps': self.total_steps,
                'step_name': step_name,
                'overall_progress': int((self.current_step / self.total_steps) * 100)
            })

    def update_step_progress(self, current, total=None, **kwargs):
        """Update progress within current step"""
        self.step_current = current
        if total:
            self.step_total = total

        if self.callback:
            progress_data = {
                'step': self.current_step,
                'total_steps': self.total_steps,
                'step_name': self.step_name,
                'step_current': current,
                'step_total': self.step_total,
                'step_percentage': int((current / self.step_total * 100)) if self.step_total > 0 else 0,
                'overall_progress': int(((self.current_step - 1 + (current / self.step_total if self.step_total > 0 else 0)) / self.total_steps) * 100),
                **kwargs
            }
            self.callback(progress_data)

    def complete(self):
        """Mark tracking as complete"""
        # Record final step time
        if self.step_name:
            step_duration = time.time() - self.step_start_time
            self.step_times[self.step_name] = step_duration

        total_duration = time.time() - self.start_time

        logger.performance_logger.info(f"All steps completed in {total_duration:.2f}s")
        logger.performance_logger.info(f"Step breakdown: {self.step_times}")

        if self.callback:
            self.callback({
                'step': self.total_steps,
                'total_steps': self.total_steps,
                'step_name': 'Complete',
                'overall_progress': 100,
                'total_duration': total_duration,
                'step_times': self.step_times
            })


# Singleton instance for app-wide background processing
background_processor = BackgroundProcessor()
