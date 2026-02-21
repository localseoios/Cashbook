"""
Backward-compatible re-export.

All classes are now consolidated in model.similarity_engine.
"""

from model.similarity_engine import OptimizedSimilarityEngine, get_optimized_engine

__all__ = ["OptimizedSimilarityEngine", "get_optimized_engine"]
