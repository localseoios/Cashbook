#!/usr/bin/env python3
"""
Webhook Manager for Cashbook API
Handles webhook subscriptions and real-time notifications
"""

import os
import sys
import json
import time
import hashlib
import hmac
import requests
import threading
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from queue import Queue
import sqlite3

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from version_info import VersionInfo

@dataclass
class WebhookSubscription:
    """Webhook subscription data structure"""
    id: str
    url: str
    events: List[str]
    secret: str
    active: bool
    created_at: str
    last_triggered: Optional[str] = None
    failure_count: int = 0
    max_failures: int = 5

@dataclass
class WebhookEvent:
    """Webhook event data structure"""
    event_type: str
    data: Dict[str, Any]
    timestamp: str
    company_name: str
    user_id: str
    event_id: str

class WebhookManager:
    """Manages webhook subscriptions and event delivery"""
    
    def __init__(self, db_path: str = "data/webhooks.db"):
        self.db_path = db_path
        self.event_queue = Queue()
        self.delivery_thread = None
        self.running = False
        self.init_database()
        
    def init_database(self):
        """Initialize webhook database"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS webhook_subscriptions (
                    id TEXT PRIMARY KEY,
                    url TEXT NOT NULL,
                    events TEXT NOT NULL,
                    secret TEXT NOT NULL,
                    active BOOLEAN DEFAULT 1,
                    created_at TEXT NOT NULL,
                    last_triggered TEXT,
                    failure_count INTEGER DEFAULT 0,
                    max_failures INTEGER DEFAULT 5
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS webhook_events (
                    id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    data TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    company_name TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    delivered BOOLEAN DEFAULT 0,
                    delivery_attempts INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS webhook_deliveries (
                    id TEXT PRIMARY KEY,
                    webhook_id TEXT NOT NULL,
                    event_id TEXT NOT NULL,
                    status_code INTEGER,
                    response_body TEXT,
                    delivery_time REAL,
                    timestamp TEXT NOT NULL,
                    success BOOLEAN DEFAULT 0
                )
            """)
    
    def subscribe(self, url: str, events: List[str], secret: str = None) -> str:
        """Subscribe to webhook events"""
        import uuid
        
        webhook_id = str(uuid.uuid4())
        if not secret:
            secret = hashlib.sha256(f"{webhook_id}{time.time()}".encode()).hexdigest()
        
        subscription = WebhookSubscription(
            id=webhook_id,
            url=url,
            events=events,
            secret=secret,
            active=True,
            created_at=datetime.now().isoformat()
        )
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO webhook_subscriptions 
                (id, url, events, secret, active, created_at, failure_count, max_failures)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                subscription.id,
                subscription.url,
                json.dumps(subscription.events),
                subscription.secret,
                subscription.active,
                subscription.created_at,
                subscription.failure_count,
                subscription.max_failures
            ))
        
        return webhook_id
    
    def unsubscribe(self, webhook_id: str) -> bool:
        """Unsubscribe from webhook events"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "UPDATE webhook_subscriptions SET active = 0 WHERE id = ?",
                (webhook_id,)
            )
            return cursor.rowcount > 0
    
    def get_subscriptions(self, active_only: bool = True) -> List[WebhookSubscription]:
        """Get all webhook subscriptions"""
        with sqlite3.connect(self.db_path) as conn:
            query = "SELECT * FROM webhook_subscriptions"
            if active_only:
                query += " WHERE active = 1"
            
            cursor = conn.execute(query)
            subscriptions = []
            
            for row in cursor.fetchall():
                subscription = WebhookSubscription(
                    id=row[0],
                    url=row[1],
                    events=json.loads(row[2]),
                    secret=row[3],
                    active=bool(row[4]),
                    created_at=row[5],
                    last_triggered=row[6],
                    failure_count=row[7],
                    max_failures=row[8]
                )
                subscriptions.append(subscription)
            
            return subscriptions
    
    def trigger_event(self, event_type: str, data: Dict[str, Any], 
                     company_name: str, user_id: str) -> str:
        """Trigger a webhook event"""
        import uuid
        
        event_id = str(uuid.uuid4())
        event = WebhookEvent(
            event_type=event_type,
            data=data,
            timestamp=datetime.now().isoformat(),
            company_name=company_name,
            user_id=user_id,
            event_id=event_id
        )
        
        # Store event in database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO webhook_events 
                (id, event_type, data, timestamp, company_name, user_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                event.event_id,
                event.event_type,
                json.dumps(event.data),
                event.timestamp,
                event.company_name,
                event.user_id,
                datetime.now().isoformat()
            ))
        
        # Add to delivery queue
        self.event_queue.put(event)
        
        # Start delivery thread if not running
        if not self.running:
            self.start_delivery_service()
        
        return event_id
    
    def start_delivery_service(self):
        """Start the webhook delivery service"""
        if self.running:
            return
        
        self.running = True
        self.delivery_thread = threading.Thread(target=self._delivery_worker, daemon=True)
        self.delivery_thread.start()
    
    def stop_delivery_service(self):
        """Stop the webhook delivery service"""
        self.running = False
        if self.delivery_thread:
            self.delivery_thread.join(timeout=5)
    
    def _delivery_worker(self):
        """Worker thread for delivering webhook events"""
        while self.running:
            try:
                # Get event from queue (blocking with timeout)
                try:
                    event = self.event_queue.get(timeout=1)
                except:
                    continue
                
                # Get active subscriptions for this event type
                subscriptions = self.get_subscriptions(active_only=True)
                matching_subscriptions = [
                    sub for sub in subscriptions 
                    if event.event_type in sub.events or '*' in sub.events
                ]
                
                # Deliver to each matching subscription
                for subscription in matching_subscriptions:
                    self._deliver_event(event, subscription)
                
                self.event_queue.task_done()
                
            except Exception as e:
                print(f"Error in webhook delivery worker: {e}")
    
    def _deliver_event(self, event: WebhookEvent, subscription: WebhookSubscription):
        """Deliver event to a specific webhook subscription"""
        try:
            # Prepare payload
            payload = {
                'event_type': event.event_type,
                'data': event.data,
                'timestamp': event.timestamp,
                'company_name': event.company_name,
                'user_id': event.user_id,
                'event_id': event.event_id,
                'webhook_id': subscription.id
            }
            
            # Create signature
            payload_json = json.dumps(payload, sort_keys=True)
            signature = hmac.new(
                subscription.secret.encode(),
                payload_json.encode(),
                hashlib.sha256
            ).hexdigest()
            
            # Prepare headers
            headers = {
                'Content-Type': 'application/json',
                'X-Webhook-Signature': f'sha256={signature}',
                'X-Webhook-Event': event.event_type,
                'X-Webhook-ID': subscription.id,
                'User-Agent': f'Cashbook-Webhook/{VersionInfo.get_version_string()}'
            }
            
            # Send request
            start_time = time.time()
            response = requests.post(
                subscription.url,
                json=payload,
                headers=headers,
                timeout=30
            )
            delivery_time = time.time() - start_time
            
            # Record delivery
            success = 200 <= response.status_code < 300
            self._record_delivery(
                subscription.id,
                event.event_id,
                response.status_code,
                response.text[:1000],  # Limit response body
                delivery_time,
                success
            )
            
            # Update subscription status
            if success:
                self._update_subscription_success(subscription.id)
            else:
                self._update_subscription_failure(subscription.id)
                
        except Exception as e:
            print(f"Error delivering webhook to {subscription.url}: {e}")
            self._record_delivery(
                subscription.id,
                event.event_id,
                0,
                str(e),
                0,
                False
            )
            self._update_subscription_failure(subscription.id)
    
    def _record_delivery(self, webhook_id: str, event_id: str, status_code: int,
                        response_body: str, delivery_time: float, success: bool):
        """Record webhook delivery attempt"""
        import uuid
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO webhook_deliveries 
                (id, webhook_id, event_id, status_code, response_body, delivery_time, timestamp, success)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                str(uuid.uuid4()),
                webhook_id,
                event_id,
                status_code,
                response_body,
                delivery_time,
                datetime.now().isoformat(),
                success
            ))
    
    def _update_subscription_success(self, webhook_id: str):
        """Update subscription after successful delivery"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE webhook_subscriptions 
                SET last_triggered = ?, failure_count = 0
                WHERE id = ?
            """, (datetime.now().isoformat(), webhook_id))
    
    def _update_subscription_failure(self, webhook_id: str):
        """Update subscription after failed delivery"""
        with sqlite3.connect(self.db_path) as conn:
            # Increment failure count
            conn.execute("""
                UPDATE webhook_subscriptions 
                SET failure_count = failure_count + 1
                WHERE id = ?
            """, (webhook_id,))
            
            # Disable if too many failures
            conn.execute("""
                UPDATE webhook_subscriptions 
                SET active = 0
                WHERE id = ? AND failure_count >= max_failures
            """, (webhook_id,))
    
    def get_delivery_stats(self, webhook_id: str = None) -> Dict[str, Any]:
        """Get webhook delivery statistics"""
        with sqlite3.connect(self.db_path) as conn:
            if webhook_id:
                query = "SELECT * FROM webhook_deliveries WHERE webhook_id = ?"
                params = (webhook_id,)
            else:
                query = "SELECT * FROM webhook_deliveries"
                params = ()
            
            cursor = conn.execute(query, params)
            deliveries = cursor.fetchall()
            
            total_deliveries = len(deliveries)
            successful_deliveries = sum(1 for d in deliveries if d[7])  # success column
            
            if total_deliveries > 0:
                success_rate = (successful_deliveries / total_deliveries) * 100
                avg_delivery_time = sum(d[5] for d in deliveries) / total_deliveries
            else:
                success_rate = 0
                avg_delivery_time = 0
            
            return {
                'total_deliveries': total_deliveries,
                'successful_deliveries': successful_deliveries,
                'failed_deliveries': total_deliveries - successful_deliveries,
                'success_rate': round(success_rate, 2),
                'average_delivery_time': round(avg_delivery_time, 3)
            }

# Global webhook manager instance
webhook_manager = WebhookManager()

# Common webhook events
WEBHOOK_EVENTS = {
    'transaction.created': 'Transaction Created',
    'transaction.updated': 'Transaction Updated', 
    'transaction.deleted': 'Transaction Deleted',
    'account.created': 'Account Created',
    'account.updated': 'Account Updated',
    'category.created': 'Category Created',
    'company.created': 'Company Created',
    'report.generated': 'Report Generated',
    'import.completed': 'Import Completed',
    'export.completed': 'Export Completed'
}
