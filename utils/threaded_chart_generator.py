"""
Threaded Chart Generator
Prevents UI freezing during chart generation by running in background threads
"""

import queue
import threading
import time
from tkinter import messagebox

from utils.performance_logger import logger
from utils.visualization import ChartGenerator


class ThreadedChartGenerator:
    """
    Wraps ChartGenerator to run chart generation in background threads
    Prevents UI freezing during long chart operations
    """

    def __init__(self, db_path, chart_canvas=None):
        self.db_path = db_path
        self.chart_canvas = chart_canvas
        self.chart_generator = ChartGenerator(db_path)
        self.current_thread = None
        self.is_generating = False
        self.progress_queue = queue.Queue()
        self.result_queue = queue.Queue()

    def generate_chart_async(self, chart_type, date_from, date_to,
                            account_id=None, limit=10, currency='NZD',
                            on_complete=None, on_error=None, on_progress=None):
        """
        Generate chart in background thread

        Args:
            chart_type: Type of chart to generate
            date_from: Start date
            date_to: End date
            account_id: Optional account filter
            limit: Result limit for applicable charts
            currency: Currency symbol
            on_complete: Callback when done
            on_error: Callback on error
            on_progress: Callback for progress updates
        """
        if self.is_generating:
            logger.import_logger.warning("Chart generation already in progress")
            if on_error:
                on_error("Chart generation already in progress")
            return False

        # Stored so check_generation_status() (polled on the main thread via
        # tk_widget.after()) can invoke them — thread_worker must never call
        # these directly, since it runs on a background thread and they
        # touch Tk widgets.
        self._on_complete = on_complete
        self._on_error = on_error
        self._on_progress = on_progress

        def thread_worker():
            """Worker thread for chart generation"""
            self.is_generating = True
            start_time = time.time()

            try:
                logger.performance_logger.info(
                    f"Starting chart generation: {chart_type} | "
                    f"Date range: {date_from} to {date_to}"
                )

                # Report progress via the queue — never call on_progress()
                # directly here, this runs on a background thread.
                self.progress_queue.put({"stage": "loading_data", "message": "Loading data..."})

                # Generate chart based on type
                if chart_type == "income_vs_expenses":
                    self.chart_generator.income_vs_expenses_bar_chart(
                        date_from, date_to, account_id
                    )
                elif chart_type == "category_breakdown":
                    self.chart_generator.category_pie_chart(
                        date_from, date_to, account_id
                    )
                elif chart_type == "monthly_trends":
                    self.chart_generator.monthly_trend_chart(
                        date_from, date_to, account_id
                    )
                elif chart_type == "balance_history":
                    self.chart_generator.balance_history_chart(
                        date_from, date_to, account_id
                    )
                elif chart_type == "cash_flow":
                    self.chart_generator.cash_flow_chart(
                        date_from, date_to, account_id
                    )
                elif chart_type == "top_expenses":
                    self.chart_generator.top_expenses_chart(
                        date_from, date_to, account_id, limit
                    )
                elif chart_type == "income_sources":
                    self.chart_generator.income_sources_chart(
                        date_from, date_to, account_id, limit
                    )
                elif chart_type == "gst_summary":
                    self.chart_generator.gst_summary_chart(
                        date_from, date_to, currency
                    )
                elif chart_type == "profit_margin":
                    self.chart_generator.profit_margin_chart(
                        date_from, date_to
                    )
                else:
                    raise ValueError(f"Unknown chart type: {chart_type}")

                duration = time.time() - start_time

                logger.performance_logger.info(
                    f"Chart generation complete: {chart_type} in {duration:.2f}s"
                )

                # Queue success result
                self.result_queue.put(('success', chart_type, duration))

            except Exception as e:
                duration = time.time() - start_time

                logger.log_error(
                    e,
                    context=f"generate_chart_async.{chart_type}",
                    date_from=date_from,
                    date_to=date_to,
                    duration=duration
                )

                # Queue error result
                self.result_queue.put(('error', str(e), duration))

            finally:
                self.is_generating = False

        # Start background thread
        self.current_thread = threading.Thread(target=thread_worker, daemon=True)
        self.current_thread.start()

        logger.import_logger.info(f"Chart generation thread started: {chart_type}")
        return True

    def check_generation_status(self, tk_widget=None):
        """
        Check if chart generation is complete
        Should be called periodically from main thread

        Args:
            tk_widget: Tkinter widget for scheduling next check

        Returns:
            True if still generating, False if done
        """
        # Drain progress updates first — safe here since this method only
        # ever runs on the main thread (called directly or via .after()).
        on_progress = getattr(self, '_on_progress', None)
        while True:
            try:
                progress_data = self.progress_queue.get_nowait()
            except queue.Empty:
                break
            if on_progress:
                on_progress(progress_data)

        try:
            result_type, result_data, duration = self.result_queue.get_nowait()

            if result_type == 'success':
                logger.import_logger.info(
                    f"Chart '{result_data}' completed successfully in {duration:.2f}s"
                )
                on_complete = getattr(self, '_on_complete', None)
                if on_complete:
                    on_complete()
                return False  # Done

            elif result_type == 'error':
                logger.error_logger.error(f"Chart generation failed: {result_data}")
                on_error = getattr(self, '_on_error', None)
                if on_error:
                    on_error(result_data)
                elif tk_widget:
                    messagebox.showerror(
                        "Chart Error",
                        f"Failed to generate chart:\n\n{result_data}\n\n"
                        "Check the log file for details."
                    )
                return False  # Done (with error)

        except queue.Empty:
            # Still processing
            if self.is_generating:
                # Schedule next check
                if tk_widget:
                    tk_widget.after(100, lambda: self.check_generation_status(tk_widget))
                return True
            else:
                return False

        return self.is_generating

    def cancel_generation(self):
        """
        Cancel current chart generation
        Note: Thread cannot be forcefully stopped, but flag is set
        """
        if self.is_generating:
            logger.import_logger.info("Chart generation cancellation requested")
            # Thread will complete, but we mark it as cancelled
            self.is_generating = False
            return True
        return False

    def is_busy(self):
        """Check if currently generating a chart"""
        return self.is_generating

    # Synchronous chart generation methods (for backward compatibility)
    # These delegate to the wrapped ChartGenerator

    def income_vs_expenses_bar_chart(self, date_from, date_to, account_id=None):
        """Generate Income vs Expenses chart (synchronous)"""
        return self.chart_generator.income_vs_expenses_bar_chart(date_from, date_to, account_id)

    def category_pie_chart(self, date_from, date_to, account_id=None):
        """Generate Category Breakdown chart (synchronous)"""
        return self.chart_generator.category_pie_chart(date_from, date_to, account_id)

    def monthly_trend_chart(self, date_from, date_to, account_id=None):
        """Generate Monthly Trends chart (synchronous)"""
        return self.chart_generator.monthly_trend_chart(date_from, date_to, account_id)

    def balance_history_chart(self, date_from, date_to, account_id=None):
        """Generate Balance History chart (synchronous)"""
        return self.chart_generator.balance_history_chart(date_from, date_to, account_id)

    def cash_flow_chart(self, date_from, date_to, account_id=None):
        """Generate Cash Flow chart (synchronous)"""
        return self.chart_generator.cash_flow_chart(date_from, date_to, account_id)

    def top_expenses_chart(self, date_from, date_to, account_id=None, limit=10):
        """Generate Top Expenses chart (synchronous)"""
        return self.chart_generator.top_expenses_chart(date_from, date_to, account_id, limit)

    def income_sources_chart(self, date_from, date_to, account_id=None, limit=10):
        """Generate Income Sources chart (synchronous)"""
        return self.chart_generator.income_sources_chart(date_from, date_to, account_id, limit)

    def gst_summary_chart(self, date_from, date_to, currency='NZD'):
        """Generate GST Summary chart (synchronous)"""
        return self.chart_generator.gst_summary_chart(date_from, date_to, currency)

    def profit_margin_chart(self, date_from, date_to):
        """Generate Profit Margin chart (synchronous)"""
        return self.chart_generator.profit_margin_chart(date_from, date_to)


def get_threaded_chart_generator(db_path, chart_canvas=None):
    """Factory function to get threaded chart generator instance"""
    return ThreadedChartGenerator(db_path, chart_canvas)
