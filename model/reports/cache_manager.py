"""
Report Cache Manager
Handles caching with smart invalidation based on data changes
"""
import logging
import os
import json
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import threading

from model.reports.formatters import REPORT_VERSION

logger = logging.getLogger(__name__)


class ReportCacheManager:
    """
    Manages report caching with smart invalidation.

    Features:
    - Version-aware cache keys
    - Data hash-based invalidation
    - TTL (time-to-live) support
    - Thread-safe operations
    """

    DEFAULT_TTL_HOURS = 24  # Cache expires after 24 hours

    def __init__(self, cache_dir: str):
        """
        Initialize cache manager.

        Args:
            cache_dir: Directory for cache files
        """
        self.cache_dir = cache_dir
        self._lock = threading.Lock()

        # Ensure cache directory exists
        os.makedirs(self.cache_dir, exist_ok=True)

        # Self-clean on construction (roughly once per company session,
        # since a cache manager is created per report/company) - nothing
        # else in the app ever calls clear_expired(), so reports/cache/
        # grew unbounded instead of self-cleaning as the TTL design implies.
        cleared = self.clear_expired()
        if cleared:
            logger.info(f"Cleared {cleared} expired report cache entries from {self.cache_dir}")
        stats = self.get_cache_stats()
        logger.debug(f"Report cache stats for {self.cache_dir}: {stats}")

    def get_cache_key(self, report_name: str, parameters: dict,
                      data_hash: str = None) -> str:
        """
        Generate a unique cache key.

        Includes:
        - Report name
        - Report version (invalidates on code changes)
        - Parameters (date range, account, etc.)
        - Data hash (optional, for data-change detection)

        Args:
            report_name: Name of the report
            parameters: Report parameters dict
            data_hash: Hash of underlying data (optional)

        Returns:
            MD5 hash string as cache key
        """
        # Sort parameters for consistent key generation
        sorted_params = sorted(parameters.items())
        param_str = json.dumps(sorted_params, default=str)

        # Include version and optional data hash
        key_parts = [
            report_name,
            REPORT_VERSION,
            param_str
        ]

        if data_hash:
            key_parts.append(data_hash)

        key_string = ":".join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()

    def get_cache_path(self, cache_key: str) -> str:
        """Get full path for cache file"""
        return os.path.join(self.cache_dir, f"{cache_key}.json")

    def save(self, cache_key: str, report_name: str, parameters: dict,
             results: Any, data_hash: str = None,
             ttl_hours: int = None) -> bool:
        """
        Save report results to cache.

        Args:
            cache_key: Cache key from get_cache_key()
            report_name: Name of the report
            parameters: Report parameters
            results: Report results to cache
            data_hash: Hash of underlying data
            ttl_hours: Time-to-live in hours (default: 24)

        Returns:
            True if saved successfully
        """
        if ttl_hours is None:
            ttl_hours = self.DEFAULT_TTL_HOURS

        cache_path = self.get_cache_path(cache_key)

        cache_data = {
            'report_name': report_name,
            'version': REPORT_VERSION,
            'parameters': parameters,
            'results': results,
            'data_hash': data_hash,
            'created_at': datetime.now().isoformat(),
            'expires_at': (datetime.now() + timedelta(hours=ttl_hours)).isoformat()
        }

        try:
            with self._lock:
                with open(cache_path, 'w') as f:
                    json.dump(cache_data, f, indent=2, default=str)
            return True
        except Exception as e:
            logger.error(f"Error saving cache: {e}")
            return False

    def load(self, cache_key: str, current_data_hash: str = None) -> Optional[Dict]:
        """
        Load report results from cache.

        Validates:
        - File exists
        - Version matches
        - Not expired (TTL)
        - Data hash matches (if provided)

        Args:
            cache_key: Cache key to load
            current_data_hash: Current data hash for validation

        Returns:
            Cached results dict or None if cache invalid
        """
        cache_path = self.get_cache_path(cache_key)

        if not os.path.exists(cache_path):
            return None

        try:
            with self._lock:
                with open(cache_path, 'r') as f:
                    cache_data = json.load(f)

            # Validate version
            if cache_data.get('version') != REPORT_VERSION:
                self.delete(cache_key)
                return None

            # Validate TTL
            expires_at = datetime.fromisoformat(cache_data.get('expires_at', ''))
            if datetime.now() > expires_at:
                self.delete(cache_key)
                return None

            # Validate data hash (if provided)
            if current_data_hash and cache_data.get('data_hash') != current_data_hash:
                self.delete(cache_key)
                return None

            return cache_data

        except Exception as e:
            logger.error(f"Error loading cache: {e}")
            return None

    def get_results(self, cache_key: str, current_data_hash: str = None) -> Optional[Any]:
        """
        Get just the results from cache (convenience method).

        Args:
            cache_key: Cache key
            current_data_hash: Current data hash for validation

        Returns:
            Cached results or None
        """
        cache_data = self.load(cache_key, current_data_hash)
        if cache_data:
            return cache_data.get('results')
        return None

    def delete(self, cache_key: str) -> bool:
        """
        Delete a specific cache entry.

        Args:
            cache_key: Cache key to delete

        Returns:
            True if deleted successfully
        """
        cache_path = self.get_cache_path(cache_key)

        try:
            if os.path.exists(cache_path):
                with self._lock:
                    os.remove(cache_path)
            return True
        except Exception as e:
            logger.error(f"Error deleting cache: {e}")
            return False

    def clear_all(self) -> bool:
        """
        Clear all cached reports.

        Returns:
            True if cleared successfully
        """
        try:
            with self._lock:
                for filename in os.listdir(self.cache_dir):
                    if filename.endswith('.json'):
                        os.remove(os.path.join(self.cache_dir, filename))
            return True
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")
            return False

    def clear_expired(self) -> int:
        """
        Clear expired cache entries.

        Returns:
            Number of entries cleared
        """
        cleared = 0
        try:
            with self._lock:
                for filename in os.listdir(self.cache_dir):
                    if not filename.endswith('.json'):
                        continue

                    cache_path = os.path.join(self.cache_dir, filename)

                    try:
                        with open(cache_path, 'r') as f:
                            cache_data = json.load(f)

                        expires_at = datetime.fromisoformat(
                            cache_data.get('expires_at', '2000-01-01')
                        )

                        if datetime.now() > expires_at:
                            try:
                                os.remove(cache_path)
                                cleared += 1
                            except FileNotFoundError:
                                pass

                    except (json.JSONDecodeError, ValueError):
                        # Invalid cache file, remove it
                        try:
                            os.remove(cache_path)
                            cleared += 1
                        except FileNotFoundError:
                            pass

            return cleared
        except Exception as e:
            logger.error(f"Error clearing expired cache: {e}")
            return cleared

    def get_cache_stats(self) -> Dict:
        """
        Get cache statistics.

        Returns:
            Dict with cache statistics
        """
        stats = {
            'total_entries': 0,
            'total_size_bytes': 0,
            'valid_entries': 0,
            'expired_entries': 0
        }

        try:
            for filename in os.listdir(self.cache_dir):
                if not filename.endswith('.json'):
                    continue

                cache_path = os.path.join(self.cache_dir, filename)
                stats['total_entries'] += 1
                stats['total_size_bytes'] += os.path.getsize(cache_path)

                try:
                    with open(cache_path, 'r') as f:
                        cache_data = json.load(f)

                    expires_at = datetime.fromisoformat(
                        cache_data.get('expires_at', '2000-01-01')
                    )

                    if datetime.now() > expires_at:
                        stats['expired_entries'] += 1
                    else:
                        stats['valid_entries'] += 1

                except Exception:
                    stats['expired_entries'] += 1

        except Exception:
            pass

        return stats


# One ReportCacheManager per cache_dir, not one shared global - the same
# fix as ReportDatabaseManager's cross-company singleton (#399). Each
# BaseReport passes its own company's cache_dir (base_report.py), so a
# bare singleton meant every company after the first silently reused the
# first company's on-disk cache directory instead of its own.
_cache_managers: dict = {}


def get_cache_manager(cache_dir: str = None) -> Optional[ReportCacheManager]:
    """Get or create the cache manager instance for this cache_dir."""
    if not cache_dir:
        return None

    manager = _cache_managers.get(cache_dir)
    if manager is None:
        manager = ReportCacheManager(cache_dir)
        _cache_managers[cache_dir] = manager
    return manager
