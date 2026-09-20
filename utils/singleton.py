"""Shared singleton base class.

Subclasses get one shared instance per class via __new__. __init__ still
runs on every call (including when __new__ returns an existing instance),
so subclasses must guard their own initialization, e.g.:

    class Foo(Singleton):
        def __init__(self):
            if self._initialized:
                return
            self._initialized = True
            ...
"""
import threading


class Singleton:
    _instances = {}
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if cls not in cls._instances:
            with cls._lock:
                if cls not in cls._instances:
                    instance = super().__new__(cls)
                    instance._initialized = False
                    cls._instances[cls] = instance
        return cls._instances[cls]
