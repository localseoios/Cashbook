import os
import json
import datetime
from abc import ABC, abstractmethod
from utils.performance_logger import logger


class Report(ABC):
    """Base class for all reports"""
    
    def __init__(self, db_path, report_name, description=""):
        self.db_path = db_path
        self.report_name = report_name
        self.description = description
        self.parameters = {}
        self.results = None
        self.created_at = None
        self.cache_dir = os.path.join(os.path.dirname(db_path), "reports", "cache")
        
        # Create cache directory if it doesn't exist
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def set_parameter(self, name, value):
        """Set a report parameter"""
        self.parameters[name] = value
    
    @abstractmethod
    def generate(self):
        """Generate the report (must be implemented by subclasses)"""
        pass

    def get_cache_key(self):
        """Generate a cache key based on report name and parameters"""
        # Sort parameters to ensure consistent cache keys
        sorted_params = sorted(self.parameters.items())
        param_str = json.dumps(sorted_params)
        
        # Create a cache key
        import hashlib
        cache_key = hashlib.md5(f"{self.report_name}:{param_str}".encode()).hexdigest()
        
        return cache_key
    
    def save_to_cache(self):
        """Save report results to cache"""
        if not self.results:
            return False
        
        cache_key = self.get_cache_key()
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
        
        try:
            with open(cache_file, 'w') as f:
                json.dump({
                    'report_name': self.report_name,
                    'description': self.description,
                    'parameters': self.parameters,
                    'results': self.results,
                    'created_at': datetime.datetime.now().isoformat()
                }, f, indent=2)
            return True
        except Exception as e:
            logger.log_error(e, context="save_to_cache")
            return False
    
    def load_from_cache(self):
        """Load report results from cache"""
        cache_key = self.get_cache_key()
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
        
        if not os.path.exists(cache_file):
            return False
        
        try:
            with open(cache_file, 'r') as f:
                data = json.load(f)
                self.results = data.get('results')
                self.created_at = data.get('created_at')
            return True
        except Exception as e:
            logger.log_error(e, context="load_from_cache")
            return False
    
    def get_export_rows(self):
        """Return this report's results as a flat list of row dicts, ready
        for CSV/Excel export. Default handles the plain list-of-dicts shape;
        subclasses whose results aren't already a flat list (e.g. a dict
        with nested sections) must override this.
        """
        if isinstance(self.results, list) and len(self.results) > 0 \
                and isinstance(self.results[0], dict):
            return self.results
        return []

    def export_to_csv(self, file_path):
        """Export report results to CSV"""
        if not self.results:
            return False

        try:
            import csv

            rows = self.get_export_rows()
            if not rows:
                return False

            headers = list(rows[0].keys())
            with open(file_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=headers)
                writer.writeheader()
                writer.writerows(rows)
            return True
        except Exception as e:
            logger.log_error(e, context="export_to_csv")
            return False

    def export_to_excel(self, file_path):
        """Export report results to Excel"""
        if not self.results:
            return False

        try:
            import pandas as pd

            rows = self.get_export_rows()
            if not rows:
                return False

            df = pd.DataFrame(rows)
            df.to_excel(file_path, index=False)
            return True
        except Exception as e:
            logger.log_error(e, context="export_to_excel")
            return False
