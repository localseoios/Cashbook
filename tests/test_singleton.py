"""Regression tests for the shared Singleton mixin (issue #532), which
replaces 5 hand-rolled __new__-based singleton implementations
(PerformanceLogger, BackgroundWorker, ServiceManager, SettingsManager,
NotificationManager).
"""
import pytest

from utils.singleton import Singleton


class _Widget(Singleton):
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.value = 0


class _OtherWidget(Singleton):
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.value = 99


@pytest.fixture(autouse=True)
def _clear_singleton_cache():
    Singleton._instances.clear()
    yield
    Singleton._instances.clear()


@pytest.mark.unit
class TestSingletonMixin:
    def test_repeated_construction_returns_the_same_instance(self):
        a = _Widget()
        b = _Widget()
        assert a is b

    def test_init_does_not_reset_state_on_second_construction(self):
        a = _Widget()
        a.value = 42
        b = _Widget()
        assert b.value == 42

    def test_two_singleton_subclasses_get_independent_instances(self):
        widget = _Widget()
        other = _OtherWidget()
        assert widget is not other
        assert widget.value == 0
        assert other.value == 99

    def test_real_singleton_classes_use_the_shared_mixin(self):
        from model.application_settings import SettingsManager
        from model.service_manager import ServiceManager
        from utils.background_worker import BackgroundWorker
        from utils.performance_logger import PerformanceLogger
        from view.components.notification_system import NotificationManager

        for cls in (SettingsManager, ServiceManager, BackgroundWorker,
                    PerformanceLogger, NotificationManager):
            assert issubclass(cls, Singleton), f"{cls.__name__} should extend Singleton"
